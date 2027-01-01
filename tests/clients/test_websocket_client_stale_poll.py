"""Unit tests for polled values that are older than an accepted command."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

from gehomesdk import ErdCode, GeAppliance, GeWebsocketClient
from gehomesdk.clients import websocket_client
from gehomesdk.clients.websocket_client import COMMAND_CONFIRMATION_TIMEOUT

MAC = "AABBCCDDEEFF"
TURBO_COOL = "0x100F"
TURBO_FREEZE = "0x100E"


class _Harness:
    """A client with one appliance, a controllable clock, and no network."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.client = GeWebsocketClient(username="user@example.com", password="secret")
        self.client.credentials = {"userId": "user-1", "endpoint": "wss://example.com"}
        self.appliance = GeAppliance(MAC, self.client)
        self.client.appliances[MAC] = self.appliance

    async def send(self, value: bool) -> None:
        """Send a command without a response."""

        async def _fake_send(_msg: dict) -> None:
            return None

        with patch.object(self.client, "_send_dict", side_effect=_fake_send):
            await self.appliance.async_set_erd_value(ErdCode.TURBO_COOL_STATUS, value)

    async def _receive(self, message: dict) -> None:
        # Replaces the module's reference only; the event loop needs the real clock
        with patch.object(websocket_client, "time", SimpleNamespace(monotonic=lambda: self.now)):
            await self.client._process_message(json.dumps(message))

    async def accept(self) -> None:
        """Receive the service's response to a command."""
        await self._receive(
            {"kind": "websocket#api", "id": f"{MAC}-setErd-{TURBO_COOL}", "success": True, "code": 200}
        )

    async def poll(self, **values: str) -> None:
        """Receive a poll response with the cached values."""
        await self._receive(
            {
                "kind": "websocket#api",
                "id": f"{MAC}-allErd",
                "success": True,
                "code": 200,
                "body": {
                    "kind": "appliance#erdList",
                    "applianceId": MAC,
                    "items": [{"erd": erd, "value": value} for erd, value in values.items()],
                },
            }
        )

    async def publish(self, value: str, erd: str = TURBO_COOL) -> None:
        """Receive a value that the appliance published."""
        await self._receive({"kind": "publish#erd", "item": {"applianceId": MAC, "erd": erd, "value": value}})

    def turbo_cool(self) -> bool | None:
        return self.appliance.get_erd_value(ErdCode.TURBO_COOL_STATUS)

    def turbo_freeze(self) -> bool | None:
        return self.appliance.get_erd_value(ErdCode.TURBO_FREEZE_STATUS)


async def _commanded_on() -> _Harness:
    """Turn a switch on that the service's cache still reports as off."""
    harness = _Harness()
    await harness.poll(**{TURBO_COOL: "00", TURBO_FREEZE: "00"})
    await harness.send(True)
    await harness.accept()
    assert harness.turbo_cool() is True
    return harness


def test_stale_poll_does_not_revert_a_command() -> None:
    """Polls keep the commanded value but still update every other ERD."""

    async def _run() -> None:
        harness = await _commanded_on()
        await harness.poll(**{TURBO_COOL: "00", TURBO_FREEZE: "01"})
        assert harness.turbo_cool() is True
        assert harness.turbo_freeze() is True

    asyncio.run(_run())


def test_stale_poll_is_recognized_in_any_case() -> None:
    """The case of the ERD code in a message does not matter."""

    async def _run() -> None:
        harness = await _commanded_on()
        await harness.poll(**{TURBO_COOL.lower(): "00"})
        assert harness.turbo_cool() is True

    asyncio.run(_run())


def test_published_value_ends_the_wait() -> None:
    """A value from the appliance is used at once, and polls count again after it."""

    async def _run() -> None:
        harness = await _commanded_on()
        await harness.publish("00")
        assert harness.turbo_cool() is False
        await harness.poll(**{TURBO_COOL: "01"})
        assert harness.turbo_cool() is True

    asyncio.run(_run())


def test_publishing_another_erd_does_not_end_the_wait() -> None:
    """Only the commanded ERD confirms the command."""

    async def _run() -> None:
        harness = await _commanded_on()
        await harness.publish("01", TURBO_FREEZE)
        await harness.poll(**{TURBO_COOL: "00"})
        assert harness.turbo_cool() is True

    asyncio.run(_run())


def test_unconfirmed_command_times_out() -> None:
    """A command that the appliance never applies does not hide its real value."""

    async def _run() -> None:
        harness = await _commanded_on()
        harness.now += COMMAND_CONFIRMATION_TIMEOUT - 1
        await harness.poll(**{TURBO_COOL: "00"})
        assert harness.turbo_cool() is True
        harness.now += 1
        await harness.poll(**{TURBO_COOL: "00"})
        assert harness.turbo_cool() is False

    asyncio.run(_run())


def test_poll_counts_until_the_command_is_accepted() -> None:
    """A command without a response does not affect polls."""

    async def _run() -> None:
        harness = _Harness()
        await harness.poll(**{TURBO_COOL: "00"})
        await harness.send(True)
        await harness.poll(**{TURBO_COOL: "00"})
        assert harness.turbo_cool() is False

    asyncio.run(_run())

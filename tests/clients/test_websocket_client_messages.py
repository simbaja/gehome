"""Unit tests for GeWebsocketClient notification and command message handling."""

import asyncio
import json
from typing import Any
from unittest.mock import patch

from gehomesdk import (
    EVENT_APPLIANCE_NOTIFICATION_RECEIVED,
    EVENT_COMMAND_RESPONSE,
    GeAppliance,
    GeWebsocketClient,
)


def _make_client() -> GeWebsocketClient:
    """Create a GeWebsocketClient configured for offline unit tests."""
    return GeWebsocketClient(
        username="user@example.com",
        password="secret",
        region="US",
        retry_interval=0.01,
        max_retry_interval=0.05,
        backoff_factor=2.0,
    )


def test_notification_history_and_push_alerts() -> None:
    """Both /message responses and push alerts emit EVENT_APPLIANCE_NOTIFICATION_RECEIVED."""

    async def _run() -> None:
        client = _make_client()
        mac = "001122334455"
        appliance = GeAppliance(mac, client)
        client.appliances[mac] = appliance

        received: list[Any] = []

        async def _on_notif(payload: Any) -> None:
            received.append(payload)

        client.add_event_handler(EVENT_APPLIANCE_NOTIFICATION_RECEIVED, _on_notif)

        history_msg = {
            "kind": "websocket#api",
            "id": f"{mac}-Request-messages",
            "success": True,
            "code": 200,
            "body": {
                "kind": "appliance#messageList",
                "applianceId": mac,
                "items": [{"id": "1", "message": "Cycle complete"}],
            },
        }
        await client._process_message(json.dumps(history_msg))

        push_msg = {
            "kind": "publish#alert",
            "item": {
                "applianceId": mac,
                "alertType": "END_OF_CYCLE",
            },
        }
        await client._process_message(json.dumps(push_msg))
        await asyncio.sleep(0)

        assert len(received) == 2
        assert received[0][0] is appliance
        assert received[0][1]["items"][0]["message"] == "Cycle complete"
        assert received[1][0] is appliance
        assert received[1][1]["item"]["alertType"] == "END_OF_CYCLE"

    asyncio.run(_run())


def test_send_command_correlation_and_response() -> None:
    """async_send_command sets a correlation ID and _process_message emits EVENT_COMMAND_RESPONSE."""

    async def _run() -> None:
        client = _make_client()
        client.credentials = {"userId": "user-1", "endpoint": "wss://example.com"}
        mac = "AABBCCDDEEFF"
        appliance = GeAppliance(mac, client)
        client.appliances[mac] = appliance

        sent: list[dict[str, Any]] = []
        responses: list[Any] = []

        async def _fake_send(msg_dict: dict[str, Any]) -> None:
            sent.append(msg_dict)

        async def _on_cmd_resp(payload: Any) -> None:
            responses.append(payload)

        client.add_event_handler(EVENT_COMMAND_RESPONSE, _on_cmd_resp)

        with patch.object(client, "_send_dict", side_effect=_fake_send):
            await client.async_send_command(appliance, "door-unlock", data=["1"])

        assert len(sent) == 1
        cmd_id = sent[0]["id"]
        assert cmd_id == f"{mac}-sendCommand-door-unlock"

        resp_msg = {
            "kind": "websocket#api",
            "id": cmd_id,
            "success": True,
            "code": 200,
            "body": {"status": "ok"},
        }
        await client._process_message(json.dumps(resp_msg))
        await asyncio.sleep(0)

        assert len(responses) == 1
        assert responses[0] == [appliance, "door-unlock", {"status": "ok"}]

    asyncio.run(_run())

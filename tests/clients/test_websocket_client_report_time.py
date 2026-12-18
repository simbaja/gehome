"""Unit tests for SmartHQ per-ERD report times (``GeAppliance.get_erd_report_time``)."""

import asyncio
import json
from typing import Any

from gehomesdk import (
    EVENT_APPLIANCE_STATE_CHANGE,
    EVENT_APPLIANCE_UPDATE_RECEIVED,
    ErdCode,
    GeAppliance,
    GeWebsocketClient,
)

MAC = "001122334455"
T1 = "2026-12-18T12:56:20.112Z"
T2 = "2026-12-18T13:56:32.629Z"


def _make_client() -> tuple[GeWebsocketClient, GeAppliance]:
    """Create an offline client with one known appliance."""
    client = GeWebsocketClient(
        username="user@example.com",
        password="secret",
        region="US",
        retry_interval=0.01,
        max_retry_interval=0.05,
        backoff_factor=2.0,
    )
    appliance = GeAppliance(MAC, client)
    client.appliances[MAC] = appliance
    return client, appliance


def _push(value: str, time: str | None) -> str:
    """A publish#erd frame for 0xd007, shaped as SmartHQ sends it."""
    item: dict[str, Any] = {"applianceId": MAC, "erd": "0xD007", "value": value}
    if time is not None:
        item["time"] = time
    return json.dumps({
        "kind": "publish#erd",
        "item": item,
        "resource": f"/appliance/{MAC}/erd/0xD007",
        "userId": "user",
    })


def _cache(value: str, time: str) -> str:
    """An allErd cache response (the reply to async_request_update)."""
    return json.dumps({
        "kind": "websocket#api",
        "id": f"{MAC}-allErd",
        "success": True,
        "code": 200,
        "request": {"method": "GET", "path": f"/v1/appliance/{MAC}/erd"},
        "body": {
            "kind": "appliance#erdList",
            "applianceId": MAC,
            "userId": "user",
            "items": [
                {"erd": "0xD006", "value": "03", "time": "2026-12-18T13:00:20.129Z"},
                {"erd": "0xD007", "value": value, "time": time},
            ],
        },
    })


def test_push_with_same_value_records_new_report_time() -> None:
    """An unchanged value with a new report time is visible as a new report."""

    async def _run() -> None:
        client, appliance = _make_client()
        changes: list[Any] = []
        received: list[Any] = []
        report_times_seen: list[str | None] = []

        async def _on_change(payload: Any) -> None:
            changes.append(payload)

        async def _on_received(payload: Any) -> None:
            received.append(payload)
            report_times_seen.append(
                appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY)
            )

        client.add_event_handler(EVENT_APPLIANCE_STATE_CHANGE, _on_change)
        client.add_event_handler(EVENT_APPLIANCE_UPDATE_RECEIVED, _on_received)

        await client._process_message(_push("0000001C", T1))
        await client._process_message(_push("0000001C", T2))
        await asyncio.sleep(0)

        assert appliance.get_erd_value(ErdCode.RESOURCE_CUMULATIVE_ENERGY) == 28
        assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) == T2
        assert appliance.get_erd_report_time("0xd007") == T2
        # The value only changed once, so existing consumers see no difference...
        assert len(changes) == 1
        # ...but handlers of the second update already see its report time.
        assert len(received) == 2
        assert report_times_seen[-1] == T2

    asyncio.run(_run())


def test_cache_response_records_report_times() -> None:
    """allErd replies carry each ERD's original report time, not the serve time."""

    async def _run() -> None:
        client, appliance = _make_client()
        await client._process_message(_cache("0000001C", T2))
        await client._process_message(_cache("0000001C", T2))

        assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) == T2
        assert (
            appliance.get_erd_report_time(ErdCode.RESOURCE_DEMAND_RESPONSE_STATE)
            == "2026-12-18T13:00:20.129Z"
        )

    asyncio.run(_run())


def test_missing_time_clears_report_time() -> None:
    """A frame without a time doesn't crash, and its value has no report time."""

    async def _run() -> None:
        client, appliance = _make_client()
        assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) is None

        await client._process_message(_push("0000001C", None))
        assert appliance.get_erd_value(ErdCode.RESOURCE_CUMULATIVE_ENERGY) == 28
        assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) is None

        await client._process_message(_push("0000001C", T1))
        await client._process_message(_push("00000020", None))
        assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) is None

    asyncio.run(_run())


def test_diagnostic_dict_includes_report_time() -> None:
    """Diagnostics show the report time next to the raw value."""

    async def _run() -> None:
        client, appliance = _make_client()
        await client._process_message(_push("0000001C", T1))
        entry = appliance.to_diagnostic_dict()["properties"]["RESOURCE_CUMULATIVE_ENERGY"]
        assert entry == {"value": 28, "raw": "0000001C", "time": T1}

    asyncio.run(_run())


def test_update_erd_value_without_report_time_is_backward_compatible() -> None:
    """Existing callers that pass no report time behave exactly as before."""
    _, appliance = _make_client()
    assert appliance.update_erd_value("0xD007", "0000001C") is True
    assert appliance.update_erd_value("0xD007", "0000001C") is False
    assert appliance.update_erd_values({"0xD007": "00000020"}) == {
        ErdCode.RESOURCE_CUMULATIVE_ENERGY: 32
    }
    assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) is None


def test_set_erd_echo_clears_report_time() -> None:
    """A value set locally has no SmartHQ report time, so the old one is dropped."""
    _, appliance = _make_client()
    appliance.update_erd_value("0xD007", "0000001C", T1)
    appliance.update_erd_value("0xD007", "00000020")
    assert appliance.get_erd_report_time(ErdCode.RESOURCE_CUMULATIVE_ENERGY) is None


def test_update_erd_values_matches_report_times_across_key_forms() -> None:
    """Report times keyed by ErdCode or another spelling still match."""
    _, appliance = _make_client()
    appliance.update_erd_values(
        {"0xD007": "0000001C"}, {ErdCode.RESOURCE_CUMULATIVE_ENERGY: T1}
    )
    assert appliance.get_erd_report_time("0xd007") == T1

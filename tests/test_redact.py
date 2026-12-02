"""Unit tests for gehomesdk redaction helpers and diagnostic snapshots."""

import logging
from unittest.mock import MagicMock

from gehomesdk import (
    REDACTED,
    ErdApplianceType,
    ErdCode,
    GeAppliance,
    UrlRedactingFilter,
    redact_identifier,
    redact_payload,
    redact_url,
    redact_urls_in_text,
)


def test_redact_identifier() -> None:
    assert redact_identifier("010000FB02C6") == "****02C6"
    assert redact_identifier("AB123456") == "****3456"
    assert redact_identifier("1234") == "****"
    assert redact_identifier("") is None
    assert redact_identifier(None) is None


def test_redact_url_masks_query_values() -> None:
    url = "wss://api.example.com/v1/ws?token=secret123&region=US"
    redacted = redact_url(url)
    assert "secret123" not in redacted
    assert "token=%2A%2AREDACTED%2A%2A" in redacted
    assert "wss://api.example.com/v1/ws?" in redacted
    assert redact_url("https://api.example.com/plain") == "https://api.example.com/plain"


def test_redact_urls_in_text_and_filter() -> None:
    msg = "Connecting to wss://api.example.com/ws?token=topsecret failed"
    sanitized = redact_urls_in_text(msg)
    assert "topsecret" not in sanitized
    assert REDACTED.replace("*", "%2A") in sanitized

    record = logging.LogRecord(
        name="websockets.client",
        level=logging.DEBUG,
        pathname=__file__,
        lineno=1,
        msg="> GET %s",
        args=("wss://api.example.com/ws?token=my_jwt",),
        exc_info=None,
    )
    assert UrlRedactingFilter().filter(record) is True
    assert "my_jwt" not in str(record.args)


def test_ge_appliance_to_diagnostic_dict_redacts_identifiers() -> None:
    client = MagicMock()
    client.client_priority = 1
    appliance = GeAppliance("AA:BB:CC:DD:EE:FF", client)
    appliance._property_cache[ErdCode.APPLIANCE_TYPE] = ErdApplianceType.OVEN
    appliance._property_cache[ErdCode.MODEL_NUMBER] = "JB645RKSS"
    appliance._property_cache[ErdCode.SERIAL_NUMBER] = "AB123456"
    appliance._raw_property_cache[ErdCode.SERIAL_NUMBER] = "4142313233343536"
    appliance.initialized = True
    appliance.set_available()

    diag = appliance.to_diagnostic_dict()
    assert diag["mac_addr"] == "****E:FF"
    assert diag["appliance_type"] == "OVEN"
    assert diag["properties"]["MODEL_NUMBER"]["value"] == "JB645RKSS"
    assert diag["properties"]["SERIAL_NUMBER"]["value"] == "****3456"
    assert "raw" not in diag["properties"]["SERIAL_NUMBER"]


def test_redact_payload_masks_secrets_identifiers_and_serial_erds() -> None:
    payload = {
        "access_token": "tok-123",
        "refresh_token": "ref-456",
        "endpoint": "wss://ws.example.com/v1?token=secret",
        "path": "/v1/appliance/001122334455/erd/0x0002",
        "body": {
            "userId": "user-987654",
            "applianceId": "001122334455",
            "jid": "001122334455_user-987654",
            "items": [
                {"erd": "0x0002", "value": "53455249414C"},
                {"erd": "0x0008", "value": "03"},
            ],
        },
    }

    redacted = redact_payload(payload)
    assert redacted["access_token"] == REDACTED
    assert redacted["refresh_token"] == REDACTED
    assert "secret" not in redacted["endpoint"]
    assert redacted["path"] == "/v1/appliance/****4455/erd/0x0002"
    assert redacted["body"]["userId"] == "****7654"
    assert redacted["body"]["applianceId"] == "****4455"
    assert redacted["body"]["jid"] == "****7654"
    assert redacted["body"]["items"][0]["value"] == "****414C"
    assert redacted["body"]["items"][1]["value"] == "03"
    # Original payload is not mutated
    assert payload["access_token"] == "tok-123"


def test_appliance_str_and_logs_redact_mac_and_serial(caplog: logging.LogRecord | object) -> None:
    import pytest

    assert isinstance(caplog, pytest.LogCaptureFixture)
    client = MagicMock()
    client.client_priority = 1
    appliance = GeAppliance("AA:BB:CC:DD:EE:FF", client)

    with caplog.at_level(logging.DEBUG, logger="gehomesdk.ge_appliance"):
        appliance.set_available()
        appliance.update_erd_values({ErdCode.SERIAL_NUMBER: "4142313233343536"})

    assert "AA:BB:CC:DD:EE:FF" not in caplog.text
    assert "4142313233343536" not in caplog.text
    assert "AB123456" not in caplog.text
    assert "****3456" in caplog.text
    assert "****E:FF" in str(appliance)
    assert "AA:BB:CC:DD:EE:FF" not in str(appliance)

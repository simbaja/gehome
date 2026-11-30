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

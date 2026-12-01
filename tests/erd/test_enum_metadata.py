"""Tests for ErdDataType.ENUM and enum option metadata."""
import enum
from unittest.mock import MagicMock

import pytest

from gehomesdk import ErdCode, ErdDataType, ErdEncoder
from gehomesdk.erd.values.laundry import MACHINE_STATE_MAP, MachineState
from gehomesdk.ge_appliance import GeAppliance


def _make_appliance(mac: str) -> GeAppliance:
    client = MagicMock()
    client.client_priority = 0
    return GeAppliance(mac, client)


@pytest.mark.parametrize(
    ("erd_code", "expected_type"),
    [
        (ErdCode.LAUNDRY_MACHINE_STATE, ErdDataType.ENUM),
        (ErdCode.LAUNDRY_CYCLE, ErdDataType.ENUM),
        (ErdCode.UPPER_OVEN_CURRENT_STATE, ErdDataType.ENUM),
        (ErdCode.DISHWASHER_CYCLE_STATE, ErdDataType.ENUM),
        (ErdCode.ESPRESSO_WATER_HARDNESS, ErdDataType.ENUM),
        (ErdCode.LAUNDRY_CONTROL_LOCK_OPTION, ErdDataType.ENUM),
        (ErdCode.MODEL_NUMBER, ErdDataType.STRING),
        (ErdCode.LOWER_OVEN_COOK_MODE, ErdDataType.STRING),
        (ErdCode.MICROWAVE_POWER_WATTS, ErdDataType.INT),
        (ErdCode.LOWER_OVEN_COOK_TIME_REMAINING, ErdDataType.TIMESPAN),
        (ErdCode.TURBO_COOL_STATUS, ErdDataType.BOOL),
        (ErdCode.DISHWASHER_REMOTE_START_COMMAND, ErdDataType.BOOL),
        ("0xffff", ErdDataType.STRING),
    ],
)
def test_get_erd_code_data_type(erd_code: ErdCode | str, expected_type: ErdDataType) -> None:
    """Verify ENUM vs non-ENUM data type classification."""
    appliance = _make_appliance("00:00:00:00:00:10")
    assert appliance.get_erd_code_data_type(erd_code) == expected_type


@pytest.mark.parametrize(
    ("erd_code", "raw_values"),
    [
        (ErdCode.LAUNDRY_MACHINE_STATE, ["00", "01", "02", "03", "04", "05", "06", "07", "08", "09", "0a", "0b"]),
        (ErdCode.LAUNDRY_CYCLE, ["00", "01", "02", "05", "18"]),
        (ErdCode.UPPER_OVEN_CURRENT_STATE, ["00", "01", "02", "03", "04"]),
        (ErdCode.DISHWASHER_CYCLE_STATE, ["00", "01", "02", "03", "04"]),
        (ErdCode.ESPRESSO_WATER_HARDNESS, ["00", "01", "02", "03"]),
    ],
)
def test_get_erd_code_options_includes_decoded_values(
    erd_code: ErdCode, raw_values: list[str]
) -> None:
    """Options are deduplicated, ordered, and include every valid stringified decoded value."""
    appliance = _make_appliance("00:00:00:00:00:11")
    options = appliance.get_erd_code_options(erd_code)

    assert options is not None
    assert len(options) > 0
    assert len(options) == len(set(options))

    for raw in raw_values:
        decoded = appliance.decode_erd_value(erd_code, raw)
        label = appliance.stringify_erd_value(decoded)
        if label is not None:
            assert label in options


def test_machine_state_options_narrowed_and_deduplicated() -> None:
    """MachineStateConverter narrows options to MACHINE_STATE_MAP values without duplicates."""
    appliance = _make_appliance("00:00:00:00:00:12")
    options = appliance.get_erd_code_options(ErdCode.LAUNDRY_MACHINE_STATE)

    assert options is not None
    assert MachineState.STATUS_DASH.stringify() not in options
    assert options.count(MachineState.STATUS_DELAY_RUN.stringify()) == 1
    expected_labels = list(dict.fromkeys(state.stringify() for state in MACHINE_STATE_MAP.values()))
    assert options == expected_labels


def test_options_skip_none_stringify_labels() -> None:
    """Enum members whose stringify() returns None are omitted from options."""
    appliance = _make_appliance("00:00:00:00:00:13")
    options = appliance.get_erd_code_options(ErdCode.WH_HEATER_MODE)

    assert options is not None
    assert all(isinstance(opt, str) for opt in options)
    assert "Unknown" not in options


@pytest.mark.parametrize(
    "erd_code",
    [
        ErdCode.MODEL_NUMBER,
        ErdCode.LOWER_OVEN_COOK_MODE,
        ErdCode.MICROWAVE_POWER_WATTS,
        ErdCode.LOWER_OVEN_COOK_TIME_REMAINING,
        ErdCode.TURBO_COOL_STATUS,
        ErdCode.DISHWASHER_REMOTE_START_COMMAND,
        "0xffff",
    ],
)
def test_get_erd_code_options_returns_none_for_non_enum(erd_code: ErdCode | str) -> None:
    """Non-enum ERDs and ERDs overridden to BOOL return None for options."""
    appliance = _make_appliance("00:00:00:00:00:14")
    assert appliance.get_erd_code_options(erd_code) is None


def test_encoder_public_helpers_and_roundtrip_compatibility() -> None:
    """ErdEncoder exposes public value_type and options helpers without breaking encode/decode."""
    encoder = ErdEncoder()
    value_type = encoder.get_value_type(ErdCode.LAUNDRY_MACHINE_STATE)
    assert value_type is MachineState
    assert isinstance(value_type, type) and issubclass(value_type, enum.Enum)

    options = encoder.get_erd_code_options(ErdCode.LAUNDRY_MACHINE_STATE)
    assert options is not None
    assert "Run" in options

    assert encoder.get_value_type("0xffff") is None
    assert encoder.get_erd_code_options("0xffff") is None

    decoded = encoder.decode_value(ErdCode.ESPRESSO_WATER_HARDNESS, "02")
    assert encoder.encode_value(ErdCode.ESPRESSO_WATER_HARDNESS, decoded) == "02"


@pytest.mark.parametrize(
    ("erd_code", "erd_property", "expected_sample"),
    [
        (ErdCode.DISHWASHER_USER_SETTING, "cycle_mode", "Auto"),
        (ErdCode.ADVANTIUM_COOK_STATUS, "cook_mode", "Convection Bake"),
        (ErdCode.MICROWAVE_STATE, "status", "Off"),
    ],
)
def test_get_erd_code_options_sub_property_enums(
    erd_code: ErdCode,
    erd_property: str,
    expected_sample: str,
) -> None:
    """Compound ERDs expose deduplicated enum options for enum-typed sub-properties."""
    appliance = _make_appliance("00:00:00:00:00:15")
    options = appliance.get_erd_code_options(erd_code, erd_property=erd_property)

    assert options is not None
    assert len(options) > 0
    assert len(options) == len(set(options))
    assert expected_sample in options


def test_get_erd_code_options_sub_property_index_suffix() -> None:
    """Bracket index suffixes on property segments are stripped during traversal."""
    appliance = _make_appliance("00:00:00:00:00:16")
    options = appliance.get_erd_code_options(ErdCode.DISHWASHER_USER_SETTING, erd_property="cycle_mode[0]")
    assert options == appliance.get_erd_code_options(ErdCode.DISHWASHER_USER_SETTING, erd_property="cycle_mode")


@pytest.mark.parametrize(
    ("erd_code", "erd_property"),
    [
        (ErdCode.DISHWASHER_USER_SETTING, "delay_hours"),
        (ErdCode.DISHWASHER_USER_SETTING, "raw_value"),
        (ErdCode.COOKTOP_STATUS, "burners"),
        (ErdCode.DISHWASHER_USER_SETTING, "nonexistent"),
        (ErdCode.DISHWASHER_USER_SETTING, "cycle_mode.nonexistent"),
        (ErdCode.DISHWASHER_USER_SETTING, ""),
        ("0xffff", "status"),
    ],
)
def test_get_erd_code_options_sub_property_returns_none(
    erd_code: ErdCode | str,
    erd_property: str,
) -> None:
    """Non-enum sub-properties and invalid/unknown property paths return None."""
    appliance = _make_appliance("00:00:00:00:00:17")
    assert appliance.get_erd_code_options(erd_code, erd_property=erd_property) is None

import pytest

from gehomesdk.erd.converters.dishwasher.erd_user_setting_converter import (
    ErdUserSettingConverter,
)
from gehomesdk.erd.values.dishwasher.erd_user_setting import (
    ErdUserSetting,
    UserSetting,
    UserCycleSetting,
    FpCycleSetting,
)


# 30008C and 30028C were observed on a Fisher & Paykel AAFD dishwasher (0x200 is the
# control lock). 043B24 is a GE GDF530PGM0CC with controls locked (simbaja/ha_gehome#59).
# FFFFFF also sets bits the SDK does not model (0x30, 0x4000).
@pytest.mark.parametrize("raw", ["30008C", "30028C", "043B24", "000000", "FFFFFF", "8C"])
def test_round_trip_preserves_raw_value(raw: str) -> None:
    converter = ErdUserSettingConverter()

    assert converter.erd_encode(converter.erd_decode(raw)).upper() == raw.upper().rjust(6, "0")


def test_encode_is_three_bytes() -> None:
    converter = ErdUserSettingConverter()

    # mute is bit 23, in the third byte
    encoded = converter.erd_encode(ErdUserSetting(mute=UserSetting.ENABLE))

    assert encoded.upper() == "800000"


def test_changing_one_field_keeps_other_bits() -> None:
    converter = ErdUserSettingConverter()
    current = converter.erd_decode("30008C")

    locked = converter.erd_encode(current._replace(lock_control=UserSetting.ENABLE))
    unlocked = converter.erd_encode(
        converter.erd_decode(locked)._replace(lock_control=UserSetting.DISABLE)
    )

    assert locked.upper() == "30028C"
    assert unlocked.upper() == "30008C"


def test_out_of_range_field_keeps_reported_bits() -> None:
    converter = ErdUserSettingConverter()
    current = converter.erd_decode("30008C")

    encoded = converter.erd_encode(current._replace(lock_control=UserSetting.INVALID))

    assert encoded.upper() == "30008C"


def test_encode_without_raw_value_uses_fields_only() -> None:
    converter = ErdUserSettingConverter()

    encoded = converter.erd_encode(
        ErdUserSetting(cycle_mode=UserCycleSetting.RINSE, lock_control=UserSetting.ENABLE)
    )

    assert encoded.upper() == "00020C"


# Captured on a Fisher & Paykel DishDrawer DDS195EU by selecting each program on the
# panel (time remaining matched the manual: 198/185/24/35/147/15 min). 000410/000412
# were reported while Delicate/Fast were running (0x400 set).
@pytest.mark.parametrize(
    ("raw", "fp_cycle", "legacy_cycle"),
    [
        ("000002", FpCycleSetting.HEAVY, UserCycleSetting.INTENSE),
        ("000004", FpCycleSetting.MEDIUM, UserCycleSetting.NORMAL),
        ("00000C", FpCycleSetting.ECO, UserCycleSetting.RINSE),
        ("000012", FpCycleSetting.FAST, UserCycleSetting.INTENSE),
        ("000010", FpCycleSetting.DELICATE, UserCycleSetting.AUTO),
        ("00000E", FpCycleSetting.RINSE, UserCycleSetting.FP_UNKNOWN),
        ("000410", FpCycleSetting.DELICATE, UserCycleSetting.AUTO),
        ("000412", FpCycleSetting.FAST, UserCycleSetting.INTENSE),
    ],
)
def test_fisher_paykel_cycle_uses_bits_1_to_4(
    raw: str, fp_cycle: FpCycleSetting, legacy_cycle: UserCycleSetting
) -> None:
    converter = ErdUserSettingConverter()
    decoded = converter.erd_decode(raw)

    assert decoded.fp_cycle_mode is fp_cycle
    # GE decoding is unchanged
    assert decoded.cycle_mode is legacy_cycle
    assert converter.erd_encode(decoded).upper() == raw


@pytest.mark.parametrize("raw", ["000000", "000006", "00001E", "00021E"])
def test_uncaptured_fisher_paykel_cycle_is_unknown_without_breaking_decode(raw: str) -> None:
    decoded = ErdUserSettingConverter().erd_decode(raw)

    assert decoded.fp_cycle_mode is FpCycleSetting.UNKNOWN
    # the rest of the setting is still decoded, not replaced by defaults
    assert decoded.raw_value == raw
    assert decoded.lock_control is (UserSetting.ENABLE if raw == "00021E" else UserSetting.DISABLE)

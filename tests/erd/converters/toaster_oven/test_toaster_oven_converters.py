from datetime import timedelta

from gehomesdk.erd import ErdCode, ErdEncoder
from gehomesdk.erd.values.toaster_oven import (
    TOASTER_OVEN_MODE_PARAMETER_ERDS,
    ErdToasterOvenCookMode,
    ErdToasterOvenDisplayBrightness,
    ErdToasterOvenModel,
    ErdToasterOvenSize,
    ToasterOvenAddTime,
    ToasterOvenCookSetting,
    ToasterOvenModeParameters,
    ToasterOvenPushNotifications,
)


def test_supported_cook_modes_decode() -> None:
    encoder = ErdEncoder()
    modes = encoder.decode_value(ErdCode.TOASTER_OVEN_SUPPORTED_COOK_MODES, "3bd80100")
    assert modes == {
        ErdToasterOvenCookMode.AIR_FRY,
        ErdToasterOvenCookMode.BAKE,
        ErdToasterOvenCookMode.ROAST,
        ErdToasterOvenCookMode.REHEAT,
        ErdToasterOvenCookMode.WARM,
        ErdToasterOvenCookMode.BAGEL,
        ErdToasterOvenCookMode.TOAST,
        ErdToasterOvenCookMode.CAKE,
        ErdToasterOvenCookMode.COOKIE_WITH_PREFERENCES,
        ErdToasterOvenCookMode.PIZZA_WITH_PREFERENCES,
    }


def test_display_brightness_round_trip() -> None:
    encoder = ErdEncoder()
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_DISPLAY_BRIGHTNESS, "02") == ErdToasterOvenDisplayBrightness.HIGH
    assert encoder.encode_value(ErdCode.TOASTER_OVEN_DISPLAY_BRIGHTNESS_CONTROL, ErdToasterOvenDisplayBrightness.MEDIUM) == "01"


def test_door_and_preheat_and_model_decode() -> None:
    encoder = ErdEncoder()
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_DOOR_STATUS, "01") is True
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_DOOR_ALARM_STATUS, "00") is False
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_PREHEAT_ENABLED, "01") is True
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_MODEL, "01") == ErdToasterOvenModel.PROFILE_SPEEDCOOK
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_REMOTE_START_TIME_REMAINING, "012c") == timedelta(minutes=5)


def test_mode_parameters_decode() -> None:
    encoder = ErdEncoder()
    raw = "00000190000002d000000000012c01c20000003c00000a8c0000c303"
    params = encoder.decode_value(ErdCode.TOASTER_OVEN_AIR_FRY_PARAMETERS, raw)
    assert params == ToasterOvenModeParameters(
        temperature=400,
        cook_time=timedelta(minutes=12),
        shade=0,
        size=ErdToasterOvenSize.SMALL,
        item_count=0,
        min_temperature=300,
        max_temperature=450,
        min_cook_time=timedelta(minutes=1),
        max_cook_time=timedelta(minutes=45),
        min_shade=0,
        max_shade=0,
        min_count=0,
        max_count=0,
        temperature_used=True,
        cook_time_used=True,
        convection_controllable=False,
        shade_used=False,
        size_used=False,
        count_used=False,
        raw_string=raw,
    )


def test_requested_mode_parameters_without_cook_mode() -> None:
    encoder = ErdEncoder()
    raw = "00000190000002d000000000"
    decoded = encoder.decode_value(ErdCode.TOASTER_OVEN_BAKE_PARAMETERS_CONTROL, raw)
    assert decoded.cook_mode is None
    assert decoded.temperature == 400
    assert decoded.cook_time == timedelta(minutes=12)

    encoded = encoder.encode_value(
        ErdCode.TOASTER_OVEN_BAKE_PARAMETERS_CONTROL,
        ToasterOvenCookSetting(
            cook_mode=ErdToasterOvenCookMode.BAKE,
            temperature=400,
            cook_time=timedelta(minutes=12),
        ),
    )
    assert encoded == raw


def test_reset_cook_parameters_round_trip() -> None:
    encoder = ErdEncoder()
    assert encoder.decode_value(ErdCode.TOASTER_OVEN_RESET_COOK_PARAMETERS, "01") == ErdToasterOvenCookMode.BAKE
    assert encoder.encode_value(ErdCode.TOASTER_OVEN_RESET_COOK_PARAMETERS, ErdToasterOvenCookMode.TOAST) == "0c"


def test_add_more_time_encode_decode() -> None:
    encoder = ErdEncoder()
    decoded = encoder.decode_value(ErdCode.TOASTER_OVEN_ADD_MORE_TIME, "0000007812345678")
    assert decoded == ToasterOvenAddTime(add_cook_time=timedelta(minutes=2), request_id=0x12345678)

    encoded = encoder.encode_value(
        ErdCode.TOASTER_OVEN_ADD_MORE_TIME,
        ToasterOvenAddTime(add_cook_time=timedelta(seconds=90), request_id=42),
    )
    assert encoded == "0000005a0000002a"

    auto_encoded = encoder.encode_value(ErdCode.TOASTER_OVEN_ADD_MORE_TIME, timedelta(minutes=1))
    assert auto_encoded[:8] == "0000003c"
    assert len(auto_encoded) == 16
    assert auto_encoded[8:] != "00000000"


def test_push_notifications_decode() -> None:
    encoder = ErdEncoder()
    notif = encoder.decode_value(ErdCode.TOASTER_OVEN_PUSH_NOTIFICATIONS, "000c")
    assert notif == ToasterOvenPushNotifications(
        target_temperature_achieved=False,
        cooking_started=False,
        cooktime_last_minute=False,
        cooking_complete=False,
        target_temperature_achieved_supported=False,
        cooking_started_supported=False,
        cooktime_last_minute_supported=True,
        cooking_complete_supported=True,
        raw_string="000c",
    )


def test_mode_parameter_mapping_covers_all_modes() -> None:
    assert set(TOASTER_OVEN_MODE_PARAMETER_ERDS) == set(ErdToasterOvenCookMode)


def test_mode_parameters_to_cook_setting_clamps_and_zeros() -> None:
    encoder = ErdEncoder()
    raw = "00000190000002d000000000012c01c20000003c00000a8c0000c303"
    params = encoder.decode_value(ErdCode.TOASTER_OVEN_AIR_FRY_PARAMETERS, raw)

    default_setting = params.to_cook_setting(ErdToasterOvenCookMode.AIR_FRY)
    assert default_setting == ToasterOvenCookSetting(
        cook_mode=ErdToasterOvenCookMode.AIR_FRY,
        temperature=400,
        cook_time=timedelta(minutes=12),
    )

    clamped = params.to_cook_setting(
        ErdToasterOvenCookMode.AIR_FRY,
        temperature=999,
        cook_time=timedelta(seconds=10),
        shade=5,
        size=ErdToasterOvenSize.LARGE,
        item_count=4,
    )
    assert clamped == ToasterOvenCookSetting(
        cook_mode=ErdToasterOvenCookMode.AIR_FRY,
        temperature=450,
        cook_time=timedelta(minutes=1),
        shade=0,
        size=None,
        item_count=0,
    )

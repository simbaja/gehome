from gehomesdk.erd.converters.cooktop import CooktopStatusExtConverter
from gehomesdk.erd.values.cooktop import BurnerStyle, ErdCooktopStatus

# Real payloads from Monogram ZDP484NGTSS (ha_gehome issue #588)
_ALL_OFF = "0001FF0101FF0101FF0300FF0001FF0101FF0101FF0200FF0000000000000000"
_GRILL_OR_GRIDDLE_ON = "0101FF0101FF0101FF0300FF0001FF0101FF0101FF0200FF0000000000000000"
_LEFT_FRONT_ON = "0141FF0101FF0101FF0300FF0001FF0101FF0101FF0200FF0000000000000000"


def test_all_off_does_not_mark_missing_center_rear_on() -> None:
    result = CooktopStatusExtConverter().erd_decode(_ALL_OFF)

    assert result.status == ErdCooktopStatus.OFF
    assert result.boolify() is False

    assert result.left_front is not None
    assert result.left_front.exists is True
    assert result.left_front.on is False
    assert result.left_front.on_off_only is True
    assert result.left_front.power_pct == 0
    assert result.left_front.style == BurnerStyle.BURNER

    assert result.center_front is not None
    assert result.center_front.exists is True
    assert result.center_front.on is False
    assert result.center_front.style == BurnerStyle.GRILL

    assert result.center_rear is not None
    assert result.center_rear.exists is False
    assert result.center_rear.on is False
    assert result.center_rear.style == BurnerStyle.NONE

    assert result.right_front is not None
    assert result.right_front.exists is True
    assert result.right_front.on is False
    assert result.right_front.style == BurnerStyle.BURNER

    assert result.right_rear is not None
    assert result.right_rear.exists is True
    assert result.right_rear.on is False
    assert result.right_rear.style == BurnerStyle.BURNER

    assert result.center_right_front is not None
    assert result.center_right_front.exists is True
    assert result.center_right_front.on is False
    assert result.center_right_front.on_off_only is True
    assert result.center_right_front.style == BurnerStyle.GRIDDLE

    assert result.center_right_rear is not None
    assert result.center_right_rear.exists is False
    assert result.center_right_rear.on is False
    assert result.center_right_rear.style == BurnerStyle.NONE


def test_grill_or_griddle_on_uses_overall_status_byte() -> None:
    result = CooktopStatusExtConverter().erd_decode(_GRILL_OR_GRIDDLE_ON)

    assert result.status == ErdCooktopStatus.BURNERS_ON
    assert result.boolify() is True
    assert result.center_rear is not None
    assert result.center_rear.exists is False
    assert result.center_rear.on is False


def test_left_front_burner_on() -> None:
    result = CooktopStatusExtConverter().erd_decode(_LEFT_FRONT_ON)

    assert result.status == ErdCooktopStatus.BURNERS_ON
    assert result.boolify() is True

    assert result.left_front is not None
    assert result.left_front.exists is True
    assert result.left_front.on is True
    assert result.left_front.on_off_only is True
    assert result.left_front.power_pct == 0

    assert result.left_rear is not None
    assert result.left_rear.on is False
    assert result.center_rear is not None
    assert result.center_rear.exists is False
    assert result.center_rear.on is False


def test_preserves_power_level_when_reported() -> None:
    # Overall ON (01), leftFront ON with 50% power (41 32 01), rest absent (00 FF 00)
    raw = "01" + "413201" + ("00FF00" * 7) + ("00" * 7)
    result = CooktopStatusExtConverter().erd_decode(raw)

    assert result.status == ErdCooktopStatus.BURNERS_ON
    assert result.left_front is not None
    assert result.left_front.exists is True
    assert result.left_front.on is True
    assert result.left_front.on_off_only is False
    assert result.left_front.power_pct == 50


def test_empty_value_returns_default() -> None:
    result = CooktopStatusExtConverter().erd_decode("")
    assert result.status == ErdCooktopStatus.DASH
    assert result.burners == {}

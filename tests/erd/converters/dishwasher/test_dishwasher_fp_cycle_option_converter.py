import pytest

from gehomesdk.erd.converters.dishwasher.erd_fp_cycle_option_converter import (
    ErdFpCycleOptionConverter,
)
from gehomesdk.erd.values.dishwasher import FpCycleOption


# Captured on a Fisher & Paykel DishDrawer DDS195EU by selecting each option on the
# panel. Time remaining for Heavy: 198 min (none), 226 (Extra Dry), 163 (Quick),
# 173 (Sanitize); Fast with Extra Dry also reported 40.
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("00", FpCycleOption.NONE),
        ("40", FpCycleOption.EXTRA_DRY),
        ("02", FpCycleOption.QUICK),
        ("04", FpCycleOption.SANITIZE),
    ],
)
def test_decode_captured_options(raw: str, expected: FpCycleOption) -> None:
    assert ErdFpCycleOptionConverter().erd_decode(raw) is expected


@pytest.mark.parametrize("raw", ["01", "42", "FF", "", "zz"])
def test_unknown_or_malformed_value_is_unknown(raw: str) -> None:
    assert ErdFpCycleOptionConverter().erd_decode(raw) is FpCycleOption.UNKNOWN

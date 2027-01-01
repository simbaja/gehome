import pytest

from gehomesdk.erd.converters.fridge.hot_water_status_converter import (
    HotWaterStatusConverter,
)
from gehomesdk.erd.values.common import ErdPresent


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("00", ErdPresent.NOT_PRESENT),
        ("01", ErdPresent.PRESENT),
        ("02", ErdPresent.NOT_PRESENT),
        ("03", ErdPresent.PRESENT),
        ("FF", ErdPresent.NA),
        ("04", ErdPresent.NA),
    ],
)
def test_brew_module(value: str, expected: ErdPresent) -> None:
    status = HotWaterStatusConverter().erd_decode(f"0000008C01{value}FF")
    assert status.brew_module == expected

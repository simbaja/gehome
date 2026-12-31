import pytest

from gehomesdk.erd.converters.fridge.fridge_ice_bucket_status_converter import (
    FridgeIceBucketStatusConverter,
)
from gehomesdk.erd.values.fridge import ErdFullNotFull

NA = ErdFullNotFull.NA
FULL = ErdFullNotFull.FULL
NOT_FULL = ErdFullNotFull.NOT_FULL


@pytest.mark.parametrize(
    ("value", "fridge", "freezer", "total"),
    [
        ("", NA, NA, NA),
        ("00", NA, NA, NA),
        ("01", NOT_FULL, NA, NOT_FULL),
        ("05", FULL, NA, FULL),
        ("02", NA, NOT_FULL, NOT_FULL),
        ("0A", NA, FULL, FULL),
        ("07", FULL, NOT_FULL, NOT_FULL),
        ("0F", FULL, FULL, FULL),
    ],
)
def test_total_status_covers_every_present_bucket(
    value: str,
    fridge: ErdFullNotFull,
    freezer: ErdFullNotFull,
    total: ErdFullNotFull,
) -> None:
    status = FridgeIceBucketStatusConverter().erd_decode(value)
    assert status.state_full_fridge == fridge
    assert status.state_full_freezer == freezer
    assert status.total_status == total

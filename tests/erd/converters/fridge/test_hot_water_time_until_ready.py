from datetime import timedelta

from gehomesdk.erd.converters.fridge.hot_water_status_converter import (
    HotWaterStatusConverter,
)


def test_time_until_ready_is_in_seconds() -> None:
    status = HotWaterStatusConverter().erd_decode("01005A8C01FFFF")
    assert status.time_until_ready == timedelta(seconds=90)

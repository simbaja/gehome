from datetime import timedelta

from gehomesdk.erd import ErdCode, ErdEncoder
from gehomesdk.erd.values.fridge import (
    FridgeCycleStatus,
    FridgeDispenserTotals,
    FridgeDoorTotals,
)


def test_door_totals() -> None:
    assert ErdEncoder().decode_value(
        ErdCode.FRIDGE_DOOR_TOTALS, "0001000000020001012CC3500000FFFF"
    ) == FridgeDoorTotals(
        freezer_open_time=timedelta(seconds=65536),
        fridge_open_time=timedelta(seconds=131073),
        fridge_left_openings=300,
        fridge_right_openings=50000,
        freezer_top_openings=0,
        freezer_bottom_openings=65535,
    )


def test_dispenser_totals() -> None:
    assert ErdEncoder().decode_value(
        ErdCode.FRIDGE_DISPENSER_TOTALS, "0001000203E80004100000060007"
    ) == FridgeDispenserTotals(
        crushed_ice_dispenses=1,
        cubed_ice_dispenses=2,
        cold_water_dispenses=1000,
        hot_water_dispenses=4,
        door_ice_maker_harvests=4096,
        freezer_ice_maker_harvests=6,
        flow_rate=7,
    )


def test_cycle_status() -> None:
    assert ErdEncoder().decode_value(
        ErdCode.FRIDGE_CYCLE_STATUS, "0001000025FE2A2102F51F060CF3461E03"
    ) == FridgeCycleStatus(
        cycle_start_time=65536,
        fridge_setpoint=37,
        freezer_setpoint=-2,
        fridge_max=42,
        fridge_min=33,
        freezer_max=2,
        freezer_min=-11,
        fridge_evaporator_max=31,
        fridge_evaporator_min=6,
        freezer_evaporator_max=12,
        freezer_evaporator_min=-13,
        ambient_temperature=70,
        ambient_humidity=30,
        fault_count=3,
    )

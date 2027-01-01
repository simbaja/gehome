from typing import NamedTuple


class FridgeCycleStatus(NamedTuple):
    """Measurements of the most recent cooling cycle, with temperatures in Fahrenheit."""

    cycle_start_time: int
    fridge_setpoint: int
    freezer_setpoint: int
    fridge_max: int
    fridge_min: int
    freezer_max: int
    freezer_min: int
    fridge_evaporator_max: int
    fridge_evaporator_min: int
    freezer_evaporator_max: int
    freezer_evaporator_min: int
    ambient_temperature: int
    ambient_humidity: int
    fault_count: int

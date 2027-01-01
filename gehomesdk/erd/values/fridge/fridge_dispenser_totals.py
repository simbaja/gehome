from typing import NamedTuple


class FridgeDispenserTotals(NamedTuple):
    """Running totals of the dispenser and ice makers. Those a model does not have are 0."""

    crushed_ice_dispenses: int
    cubed_ice_dispenses: int
    cold_water_dispenses: int
    hot_water_dispenses: int
    door_ice_maker_harvests: int
    freezer_ice_maker_harvests: int
    flow_rate: int

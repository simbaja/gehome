from ...values.fridge import FridgeDispenserTotals
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int


class FridgeDispenserTotalsConverter(ErdReadOnlyConverter[FridgeDispenserTotals]):
    def erd_decode(self, value: str) -> FridgeDispenserTotals:
        """Decode seven 2 byte values. GE does not document the unit of the flow rate."""
        return FridgeDispenserTotals(
            crushed_ice_dispenses=erd_decode_int(value[0:4]),
            cubed_ice_dispenses=erd_decode_int(value[4:8]),
            cold_water_dispenses=erd_decode_int(value[8:12]),
            hot_water_dispenses=erd_decode_int(value[12:16]),
            door_ice_maker_harvests=erd_decode_int(value[16:20]),
            freezer_ice_maker_harvests=erd_decode_int(value[20:24]),
            flow_rate=erd_decode_int(value[24:28]),
        )

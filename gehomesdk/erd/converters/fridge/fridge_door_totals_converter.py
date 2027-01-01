from datetime import timedelta

from ...values.fridge import FridgeDoorTotals
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int


class FridgeDoorTotalsConverter(ErdReadOnlyConverter[FridgeDoorTotals]):
    def erd_decode(self, value: str) -> FridgeDoorTotals:
        """Decode two 4 byte open times in seconds, followed by four 2 byte counts."""
        return FridgeDoorTotals(
            freezer_open_time=timedelta(seconds=erd_decode_int(value[0:8])),
            fridge_open_time=timedelta(seconds=erd_decode_int(value[8:16])),
            fridge_left_openings=erd_decode_int(value[16:20]),
            fridge_right_openings=erd_decode_int(value[20:24]),
            freezer_top_openings=erd_decode_int(value[24:28]),
            freezer_bottom_openings=erd_decode_int(value[28:32]),
        )

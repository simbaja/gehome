from datetime import timedelta
from typing import NamedTuple


class FridgeDoorTotals(NamedTuple):
    """Running totals of the doors. The counts of doors a model does not have are 0."""

    freezer_open_time: timedelta
    fridge_open_time: timedelta
    fridge_left_openings: int
    fridge_right_openings: int
    freezer_top_openings: int
    freezer_bottom_openings: int

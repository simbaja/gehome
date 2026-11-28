from datetime import timedelta
from typing import NamedTuple


class ToasterOvenAddTime(NamedTuple):
    """Payload for adding cook time to an active toaster oven cycle (0x922E)."""

    add_cook_time: timedelta = timedelta(0)
    request_id: int = 0

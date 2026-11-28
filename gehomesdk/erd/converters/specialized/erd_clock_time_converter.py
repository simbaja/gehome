from datetime import time
import logging

from ..abstract import ErdReadWriteConverter
from ..primitives import erd_decode_int, erd_encode_int

_LOGGER = logging.getLogger(__name__)


class ErdClockTimeConverter(ErdReadWriteConverter[time | None]):
    """Decodes and encodes the 3-byte appliance clock time ERD (0x0005)."""

    def erd_decode(self, value: str) -> time | None:
        if not value or len(value) < 6:
            return None
        try:
            hour = erd_decode_int(value[0:2])
            minute = erd_decode_int(value[2:4])
            second = erd_decode_int(value[4:6])
            return time(hour=hour, minute=minute, second=second)
        except (ValueError, IndexError):
            _LOGGER.debug("Could not decode clock time, raw value %s", value)
            return None

    def erd_encode(self, value: time | None) -> str:
        if value is None:
            return "FFFFFF"
        return (
            erd_encode_int(value.hour, 1)
            + erd_encode_int(value.minute, 1)
            + erd_encode_int(value.second, 1)
        )

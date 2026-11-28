from datetime import timedelta
import logging
import random

from ..abstract import ErdReadWriteConverter
from ..primitives import erd_decode_int, erd_encode_int
from ...values.toaster_oven import ToasterOvenAddTime

_LOGGER = logging.getLogger(__name__)


class ToasterOvenAddTimeConverter(ErdReadWriteConverter[ToasterOvenAddTime]):
    """Decodes and encodes the 8-byte toaster oven add-more-time ERD (0x922E)."""

    def erd_decode(self, value: str) -> ToasterOvenAddTime:
        if not value or len(value) < 16:
            return ToasterOvenAddTime()
        try:
            seconds = erd_decode_int(value[0:8])
            request_id = erd_decode_int(value[8:16])
            return ToasterOvenAddTime(
                add_cook_time=timedelta(seconds=seconds),
                request_id=request_id,
            )
        except (ValueError, IndexError):
            _LOGGER.warning("Could not decode toaster oven add time, raw value %s", value)
            return ToasterOvenAddTime()

    def erd_encode(self, value: ToasterOvenAddTime | timedelta | int) -> str:
        if isinstance(value, ToasterOvenAddTime):
            seconds = int(value.add_cook_time.total_seconds())
            request_id = value.request_id or random.randint(1, 0xFFFFFFFF)
        elif isinstance(value, timedelta):
            seconds = int(value.total_seconds())
            request_id = random.randint(1, 0xFFFFFFFF)
        else:
            seconds = int(value)
            request_id = random.randint(1, 0xFFFFFFFF)
        return erd_encode_int(seconds, 4) + erd_encode_int(request_id, 4)

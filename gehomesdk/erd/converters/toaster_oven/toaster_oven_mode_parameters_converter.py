from datetime import timedelta
import logging

from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int
from ...values.toaster_oven import ErdToasterOvenSize, ToasterOvenModeParameters

_LOGGER = logging.getLogger(__name__)


class ToasterOvenModeParametersConverter(ErdReadOnlyConverter[ToasterOvenModeParameters]):
    """Decodes the 28-byte per-mode toaster oven cooking parameters (0x920A..0x9238)."""

    def erd_decode(self, value: str) -> ToasterOvenModeParameters:
        if not value or len(value) < 56:
            return ToasterOvenModeParameters(raw_string=value)
        try:
            shade = erd_decode_int(value[0:2])
            size_code = erd_decode_int(value[2:4])
            temperature = erd_decode_int(value[4:8])
            cook_time = timedelta(seconds=erd_decode_int(value[8:16]))
            item_count = erd_decode_int(value[16:18])
            min_count = erd_decode_int(value[18:20])
            max_count = erd_decode_int(value[20:22])
            min_temperature = erd_decode_int(value[24:28])
            max_temperature = erd_decode_int(value[28:32])
            min_cook_time = timedelta(seconds=erd_decode_int(value[32:40]))
            max_cook_time = timedelta(seconds=erd_decode_int(value[40:48]))
            min_shade = erd_decode_int(value[48:50])
            max_shade = erd_decode_int(value[50:52])
            flags_b0 = erd_decode_int(value[52:54])

            try:
                size = ErdToasterOvenSize(size_code)
            except ValueError:
                size = None

            return ToasterOvenModeParameters(
                temperature=temperature,
                cook_time=cook_time,
                shade=shade,
                size=size,
                item_count=item_count,
                min_temperature=min_temperature,
                max_temperature=max_temperature,
                min_cook_time=min_cook_time,
                max_cook_time=max_cook_time,
                min_shade=min_shade,
                max_shade=max_shade,
                min_count=min_count,
                max_count=max_count,
                temperature_used=bool(flags_b0 & 0x01),
                cook_time_used=bool(flags_b0 & 0x02),
                convection_controllable=bool(flags_b0 & 0x04),
                shade_used=bool(flags_b0 & 0x08),
                size_used=bool(flags_b0 & 0x10),
                count_used=bool(flags_b0 & 0x20),
                raw_string=value,
            )
        except (ValueError, IndexError):
            _LOGGER.warning("Could not decode toaster oven mode parameters, raw value %s", value)
            return ToasterOvenModeParameters(raw_string=value)

import logging

from ..abstract import ErdReadWriteConverter
from ..primitives import erd_decode_int, erd_encode_int
from ...values.toaster_oven import ErdToasterOvenDisplayBrightness

_LOGGER = logging.getLogger(__name__)


class ErdToasterOvenDisplayBrightnessConverter(ErdReadWriteConverter[ErdToasterOvenDisplayBrightness]):
    """Decodes and encodes the toaster oven / SDA display brightness setting (0x9203/0x9204)."""

    def erd_decode(self, value: str) -> ErdToasterOvenDisplayBrightness:
        try:
            return ErdToasterOvenDisplayBrightness(erd_decode_int(value))
        except (ValueError, KeyError):
            _LOGGER.warning("Unknown toaster oven display brightness %s, using LOW", value)
            return ErdToasterOvenDisplayBrightness.LOW

    def erd_encode(self, value: ErdToasterOvenDisplayBrightness | int) -> str:
        enum_val = ErdToasterOvenDisplayBrightness(value)
        return erd_encode_int(enum_val.value, 1)

import logging

from ..abstract import ErdReadWriteConverter
from ..primitives import erd_decode_int, erd_encode_int
from ...values.toaster_oven import ErdToasterOvenCookMode

_LOGGER = logging.getLogger(__name__)


class ErdToasterOvenCookModeConverter(ErdReadWriteConverter[ErdToasterOvenCookMode]):
    """Decodes and encodes a single-byte toaster oven cook mode enum (e.g. 0x9225)."""

    def erd_decode(self, value: str) -> ErdToasterOvenCookMode:
        try:
            return ErdToasterOvenCookMode(erd_decode_int(value))
        except (ValueError, KeyError):
            _LOGGER.warning("Unknown toaster oven cook mode %s, using AIR_FRY", value)
            return ErdToasterOvenCookMode.AIR_FRY

    def erd_encode(self, value: ErdToasterOvenCookMode | int) -> str:
        enum_val = ErdToasterOvenCookMode(value)
        return erd_encode_int(enum_val.value, 1)

import logging

from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_bytes
from ...values.toaster_oven import ErdToasterOvenCookMode

_LOGGER = logging.getLogger(__name__)


class ErdToasterOvenSupportedCookModesConverter(ErdReadOnlyConverter[set[ErdToasterOvenCookMode]]):
    """Decodes the 4-byte toaster oven supported cook modes bitmask (0x9200)."""

    def erd_decode(self, value: str) -> set[ErdToasterOvenCookMode]:
        if not value:
            return set()
        try:
            mask = int.from_bytes(erd_decode_bytes(value), "little")
        except ValueError:
            _LOGGER.warning("Could not decode toaster oven supported cook modes, raw value %s", value)
            return set()
        return {
            mode
            for mode in ErdToasterOvenCookMode
            if mask & (1 << mode.value)
        }

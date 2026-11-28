import logging

from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int
from ...values.toaster_oven import ErdToasterOvenModel

_LOGGER = logging.getLogger(__name__)


class ErdToasterOvenModelConverter(ErdReadOnlyConverter[ErdToasterOvenModel]):
    """Decodes the toaster oven model type (0x9237)."""

    def erd_decode(self, value: str) -> ErdToasterOvenModel:
        try:
            return ErdToasterOvenModel(erd_decode_int(value))
        except (ValueError, KeyError):
            _LOGGER.warning("Unknown toaster oven model %s, using LEGACY", value)
            return ErdToasterOvenModel.LEGACY

import logging

from ...values.dishwasher import FpCycleOption
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int

_LOGGER = logging.getLogger(__name__)

class ErdFpCycleOptionConverter(ErdReadOnlyConverter[FpCycleOption]):
    def erd_decode(self, value: str) -> FpCycleOption:
        """ Decodes the Fisher & Paykel DishDrawer cycle option """
        try:
            return FpCycleOption(erd_decode_int(value))
        except (ValueError, KeyError):
            return FpCycleOption.UNKNOWN

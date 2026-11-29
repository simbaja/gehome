import logging

from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_bytes, erd_decode_int
from ...values.dishwasher import ErdErrorState

_LOGGER = logging.getLogger(__name__)


class ErdErrorStateConverter(ErdReadOnlyConverter[ErdErrorState]):
    def erd_decode(self, value: str) -> ErdErrorState:
        if not value:
            return ErdErrorState()

        try:
            raw = erd_decode_bytes(value)
            if len(raw) >= 2:
                error_id = raw[0]
                active = bool(raw[1])
            else:
                error_id = erd_decode_int(value)
                active = error_id != 0

            return ErdErrorState(
                id=error_id,
                active=active,
                raw_value=value,
            )
        except Exception:
            _LOGGER.exception("Could not construct error state, using default.")
            return ErdErrorState(raw_value=value)

import logging
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int
from ...values.laundry import ErdMachineState, MachineState, MACHINE_STATE_MAP

_LOGGER = logging.getLogger(__name__)

class MachineStateConverter(ErdReadOnlyConverter[MachineState]):
    def get_enum_values(self) -> list[MachineState]:
        return list(MACHINE_STATE_MAP.values())

    def erd_decode(self, value: str) -> MachineState:
        try:
            om = ErdMachineState(erd_decode_int(value))
            return MACHINE_STATE_MAP[om]
        except (KeyError, ValueError):
            return MachineState.STATUS_OFF

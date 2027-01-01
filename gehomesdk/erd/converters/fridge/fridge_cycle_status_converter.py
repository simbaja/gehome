from ...values.fridge import FridgeCycleStatus
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int, erd_decode_signed_byte


class FridgeCycleStatusConverter(ErdReadOnlyConverter[FridgeCycleStatus]):
    def erd_decode(self, value: str) -> FridgeCycleStatus:
        """Decode the 17 byte status of the most recent cooling cycle.

        Bytes 0-3 are the start time, whose reference GE does not document. Bytes
        4-14 are signed temperatures, and bytes 15 and 16 are unsigned.
        """
        return FridgeCycleStatus(
            cycle_start_time=erd_decode_int(value[0:8]),
            fridge_setpoint=erd_decode_signed_byte(value[8:10]),
            freezer_setpoint=erd_decode_signed_byte(value[10:12]),
            fridge_max=erd_decode_signed_byte(value[12:14]),
            fridge_min=erd_decode_signed_byte(value[14:16]),
            freezer_max=erd_decode_signed_byte(value[16:18]),
            freezer_min=erd_decode_signed_byte(value[18:20]),
            fridge_evaporator_max=erd_decode_signed_byte(value[20:22]),
            fridge_evaporator_min=erd_decode_signed_byte(value[22:24]),
            freezer_evaporator_max=erd_decode_signed_byte(value[24:26]),
            freezer_evaporator_min=erd_decode_signed_byte(value[26:28]),
            ambient_temperature=erd_decode_signed_byte(value[28:30]),
            ambient_humidity=erd_decode_int(value[30:32]),
            fault_count=erd_decode_int(value[32:34]),
        )

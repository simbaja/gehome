import logging
from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int
from ...values.cooktop import Burner, BurnerStyle, CooktopStatus, ErdCooktopStatus

_LOGGER = logging.getLogger(__name__)

# ERD 0x5522 (Extended Cooktop Status) stores overall status in byte 0
# (0=Off, 1=On, 255=Not supported), followed by eight 3-byte burner records:
#   offset+0: flags bitfield (same layout as 0x5520: bit 0=supported/exists,
#             bit 2=warming zone/on_off_only, bit 5=bridge/synchronized, bit 6=on)
#   offset+1: power level (bits 0..6; 0xFF when not supported / on-off only)
#   offset+2: burner style (0=None, 1=Burner, 2=Griddle, 3=Grill)
_BURNER_OFFSETS: tuple[tuple[str, int], ...] = (
    ("leftFront", 1),
    ("leftRear", 4),
    ("centerFront", 7),
    ("centerRear", 10),
    ("rightFront", 13),
    ("rightRear", 16),
    ("centerRightFront", 19),
    ("centerRightRear", 22),
)


class CooktopStatusExtConverter(ErdReadOnlyConverter[CooktopStatus]):
    def erd_decode(self, value: str) -> CooktopStatus:
        if not value:
            return CooktopStatus.DEFAULT()

        try:
            # break the string into two character segments and parse as ints
            vals = [erd_decode_int(value[i:i + 2]) for i in range(0, len(value), 2)]
            burners = {}

            for name, offset in _BURNER_OFFSETS:
                if offset + 2 >= len(vals):
                    break
                flags = vals[offset]
                power = vals[offset + 1]
                style_raw = vals[offset + 2]
                burners[name] = self._decode_burner(flags, power, style_raw)

            try:
                status = ErdCooktopStatus(vals[0])
            except ValueError:
                status = ErdCooktopStatus.OFF

            if status == ErdCooktopStatus.OFF and any(
                x.exists and x.on for x in burners.values()
            ):
                status = ErdCooktopStatus.BURNERS_ON

            return CooktopStatus(status, burners, value)
        except Exception:
            _LOGGER.error("Could not convert cooktop status.", exc_info=True)
            return CooktopStatus(ErdCooktopStatus.DASH, {}, value)

    def _decode_burner(self, flags: int, power: int, style_raw: int) -> Burner:
        # When power is 0xFF (not reported), treat existing burners as on/off
        # only with 0 power so consumers do not report a bogus 127% level.
        if power == 0xFF:
            if flags & 1:
                flags |= 1 << 2
            power = 0
        try:
            style = BurnerStyle(style_raw)
        except ValueError:
            style = None
        return Burner(flags, power, style)

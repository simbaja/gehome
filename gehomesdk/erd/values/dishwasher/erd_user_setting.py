import enum
from typing import NamedTuple

@enum.unique
class UserSetting(enum.Enum):
    DISABLE = 0
    ENABLE = 1
    INVALID = 255

@enum.unique
class UserCycleSetting(enum.Enum):
    AUTO = 0
    INTENSE = 1
    NORMAL = 2
    DELICATE = 3
    THIRTY_MIN = 4
    ECO = 5
    RINSE = 6
    FP_UNKNOWN = 7
    UNKNOWN = 255

@enum.unique
class FpCycleSetting(enum.Enum):
    """Cycle selection on Fisher & Paykel DishDrawers.

    F&P drawers report the cycle in bits 1-4 of the user setting ERD (GE units use
    bits 1-3), with their own numbering. Values captured on a DDS195EU by selecting
    each program on the panel and checking the reported time remaining.
    """
    HEAVY = 1
    MEDIUM = 2
    ECO = 6
    RINSE = 7
    DELICATE = 8
    FAST = 9
    UNKNOWN = 255

    @classmethod
    def _missing_(cls, value):
        # values not captured yet must not break decoding of the whole user setting
        return cls.UNKNOWN

@enum.unique
class UserWashTempSetting(enum.Enum):
    NORMAL = 0
    BOOST = 1
    SANITIZE = 2
    BOOST_AND_SANITIZE = 3
    UNKNOWN = 255

@enum.unique
class UserDryOptionSetting(enum.Enum):
    OFF = 0
    POWER_DRY = 1
    MAX_DRY = 2
    FP_UNKNOWN_3 = 3
    UNKNOWN = 255

@enum.unique
class UserWashZoneSetting(enum.Enum):
    BOTH = 0
    LOWER = 1
    UPPER = 2
    BOTH_ALT = 3
    UNKNOWN = 255

class ErdUserSetting (NamedTuple):
    mute: UserSetting = UserSetting.DISABLE
    demo_mode: UserSetting = UserSetting.DISABLE
    lock_control: UserSetting = UserSetting.DISABLE
    sabbath: UserSetting = UserSetting.DISABLE
    cycle_mode: UserCycleSetting = UserCycleSetting.AUTO
    presoak: UserSetting = UserSetting.DISABLE
    bottle_jet: UserSetting = UserSetting.DISABLE
    wash_temp: UserWashTempSetting = UserWashTempSetting.NORMAL
    rinse_aid: UserSetting = UserSetting.DISABLE
    dry_option: UserDryOptionSetting = UserDryOptionSetting.OFF
    wash_zone: UserWashZoneSetting = UserWashZoneSetting.BOTH
    delay_hours: int = 0
    wifi_enabled: UserSetting = UserSetting.DISABLE
    raw_value: str | None = None
    fp_cycle_mode: FpCycleSetting = FpCycleSetting.UNKNOWN

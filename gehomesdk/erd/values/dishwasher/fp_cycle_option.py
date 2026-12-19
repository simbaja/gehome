import enum


@enum.unique
class FpCycleOption(enum.Enum):
    """Cycle option selected on a Fisher & Paykel DishDrawer (ERD 0x3086).

    Only one option can be selected at a time. Values captured on a DDS195EU by
    selecting each option on the panel; the reported time remaining changed as the
    manual describes (Extra Dry longer, Quick shorter).
    """
    NONE = 0x00
    QUICK = 0x02
    SANITIZE = 0x04
    EXTRA_DRY = 0x40
    UNKNOWN = 255

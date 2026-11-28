import enum


@enum.unique
class ErdToasterOvenModel(enum.Enum):
    """Configuration model of the toaster oven (0x9237)."""

    LEGACY = 0
    PROFILE_SPEEDCOOK = 1

    def stringify(self, **kwargs) -> str | None:
        return self.name.replace("_", " ").title()

    def __str__(self) -> str:
        return self.stringify() or ""

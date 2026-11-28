import enum


@enum.unique
class ErdToasterOvenDisplayBrightness(enum.Enum):
    """Display brightness settings for small domestic appliances (0x9203/0x9204)."""

    LOW = 0
    MEDIUM = 1
    HIGH = 2

    def stringify(self, **kwargs) -> str | None:
        return self.name.replace("_", " ").title()

    def __str__(self) -> str:
        return self.stringify() or ""

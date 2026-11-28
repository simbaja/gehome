from datetime import timedelta
from typing import NamedTuple

from .erd_toaster_oven_cook_mode import ErdToasterOvenCookMode
from .erd_toaster_oven_size import ErdToasterOvenSize
from .toaster_oven_cook_setting import ToasterOvenCookSetting


def _clamp_int(val: int, min_val: int, max_val: int) -> int:
    if min_val and val < min_val:
        return min_val
    if max_val and val > max_val:
        return max_val
    return val


def _clamp_td(val: timedelta, min_val: timedelta, max_val: timedelta) -> timedelta:
    if min_val and val < min_val:
        return min_val
    if max_val and val > max_val:
        return max_val
    return val


class ToasterOvenModeParameters(NamedTuple):
    """Per-mode current cooking parameters and limits (28-byte 0x920A..0x9238)."""

    temperature: int = 0
    cook_time: timedelta = timedelta(0)
    shade: int = 0
    size: ErdToasterOvenSize | None = None
    item_count: int = 0
    min_temperature: int = 0
    max_temperature: int = 0
    min_cook_time: timedelta = timedelta(0)
    max_cook_time: timedelta = timedelta(0)
    min_shade: int = 0
    max_shade: int = 0
    min_count: int = 0
    max_count: int = 0
    temperature_used: bool = False
    cook_time_used: bool = False
    convection_controllable: bool = False
    shade_used: bool = False
    size_used: bool = False
    count_used: bool = False
    raw_string: str | None = None

    def to_cook_setting(
        self,
        cook_mode: ErdToasterOvenCookMode,
        *,
        temperature: int | None = None,
        cook_time: timedelta | None = None,
        shade: int | None = None,
        size: ErdToasterOvenSize | None = None,
        item_count: int | None = None,
        preferences: int = 0,
    ) -> ToasterOvenCookSetting:
        """Build a ToasterOvenCookSetting using this mode's defaults, active fields, and limits."""
        final_temp = (
            _clamp_int(
                temperature if temperature is not None else self.temperature,
                self.min_temperature,
                self.max_temperature,
            )
            if self.temperature_used
            else 0
        )
        final_time = (
            _clamp_td(
                cook_time if cook_time is not None else self.cook_time,
                self.min_cook_time,
                self.max_cook_time,
            )
            if self.cook_time_used
            else timedelta(0)
        )
        final_shade = (
            _clamp_int(
                shade if shade is not None else self.shade,
                self.min_shade,
                self.max_shade,
            )
            if self.shade_used
            else 0
        )
        final_size = (size if size is not None else self.size) if self.size_used else None
        final_count = (
            _clamp_int(
                item_count if item_count is not None else self.item_count,
                self.min_count,
                self.max_count,
            )
            if self.count_used
            else 0
        )
        return ToasterOvenCookSetting(
            cook_mode=cook_mode,
            temperature=final_temp,
            cook_time=final_time,
            shade=final_shade,
            size=final_size,
            item_count=final_count,
            preferences=preferences,
        )

    def stringify(self, **kwargs) -> str | None:
        """Format ToasterOvenModeParameters summary."""
        parts: list[str] = []
        if self.temperature_used:
            temp_units = kwargs.get("temp_units", "°")
            parts.append(f"{self.temperature}{temp_units}")
        if self.cook_time_used:
            parts.append(str(self.cook_time))
        if self.shade_used:
            parts.append(f"shade {self.shade}")
        if self.size_used and self.size is not None:
            parts.append(str(self.size))
        if self.count_used:
            parts.append(f"count {self.item_count}")
        return ", ".join(parts) if parts else None

    def __str__(self) -> str:
        return self.stringify() or ""

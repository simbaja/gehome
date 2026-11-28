from typing import NamedTuple


class ToasterOvenPushNotifications(NamedTuple):
    """Toaster oven cooking push notification flags and capabilities (0x9236)."""

    target_temperature_achieved: bool = False
    cooking_started: bool = False
    cooktime_last_minute: bool = False
    cooking_complete: bool = False
    target_temperature_achieved_supported: bool = False
    cooking_started_supported: bool = False
    cooktime_last_minute_supported: bool = False
    cooking_complete_supported: bool = False
    raw_string: str | None = None

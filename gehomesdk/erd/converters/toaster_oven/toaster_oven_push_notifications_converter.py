import logging

from ..abstract import ErdReadOnlyConverter
from ..primitives import erd_decode_int
from ...values.toaster_oven import ToasterOvenPushNotifications

_LOGGER = logging.getLogger(__name__)


class ToasterOvenPushNotificationsConverter(ErdReadOnlyConverter[ToasterOvenPushNotifications]):
    """Decodes the 2-byte toaster oven cooking push notifications bitmask (0x9236)."""

    def erd_decode(self, value: str) -> ToasterOvenPushNotifications:
        if not value or len(value) < 4:
            return ToasterOvenPushNotifications(raw_string=value)
        try:
            active_byte = erd_decode_int(value[0:2])
            supported_byte = erd_decode_int(value[2:4])
            return ToasterOvenPushNotifications(
                target_temperature_achieved=bool(active_byte & 0x01),
                cooking_started=bool(active_byte & 0x02),
                cooktime_last_minute=bool(active_byte & 0x04),
                cooking_complete=bool(active_byte & 0x08),
                target_temperature_achieved_supported=bool(supported_byte & 0x01),
                cooking_started_supported=bool(supported_byte & 0x02),
                cooktime_last_minute_supported=bool(supported_byte & 0x04),
                cooking_complete_supported=bool(supported_byte & 0x08),
                raw_string=value,
            )
        except (ValueError, IndexError):
            _LOGGER.warning("Could not decode toaster oven push notifications, raw value %s", value)
            return ToasterOvenPushNotifications(raw_string=value)

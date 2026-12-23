"""Data model for GE kitchen appliances"""

import enum
import logging
from weakref import WeakValueDictionary
from typing import Any, TYPE_CHECKING

from .erd import (
    ErdCode, 
    ErdCodeType, 
    ErdCodeClass, 
    ErdApplianceType, 
    ErdEncoder, 
    ErdDataType,
)
from .redact import REDACTED, redact_identifier

if TYPE_CHECKING:
    from .clients import GeBaseClient

_LOGGER = logging.getLogger(__name__)


class GeAppliance:
    """Base class shared by all appliances"""

    # Registry of initialized appliances
    _appliance_cache = WeakValueDictionary()

    def __new__(cls, mac_addr: str, client: "GeBaseClient", *args, **kwargs):
        try:
            obj: GeAppliance = cls._appliance_cache[mac_addr]
        except KeyError:
            obj = super().__new__(cls)
            obj.__init__(mac_addr, client)
            cls._appliance_cache[obj.mac_addr] = obj
            return obj
        else:
            if client.client_priority >= obj.client.client_priority:
                obj.client = client
        return obj

    def __init__(self, mac_addr: str, client: "GeBaseClient"):
        self._available = False
        self._mac_addr = mac_addr.upper()
        self._message_id = 0
        self._property_cache: dict[ErdCodeType, Any] = {}
        self._raw_property_cache: dict[ErdCodeType, str] = {}
        self._erd_report_times: dict[ErdCodeType, str] = {}
        self._features = []
        self.client = client
        self.initialized = False
        self._encoder = ErdEncoder()

    @property
    def mac_addr(self) -> str:
        return self._mac_addr.upper()

    @property
    def known_properties(self) -> set[ErdCodeType]:
        return set(self._property_cache)

    @property
    def features(self) -> list[str]:
        return list(self._features)

    @features.setter
    def features(self, value: list[str]):
        """Sets the features for this appliance"""
        self._features = list(value)        

    async def get_messages(self):
        await self.client.async_request_message(self)

    async def async_request_update(self):
        """Request the appliance send a full state update"""
        await self.client.async_request_update(self)

    async def async_request_features(self):
        """Request the appliance send its supported features."""
        await self.client.async_request_features(self)

    def set_available(self):
        _LOGGER.info("%s marked available", redact_identifier(self.mac_addr))
        self._available = True

    def set_unavailable(self):
        _LOGGER.warning("%s marked unavailable", redact_identifier(self.mac_addr))
        self._available = False

    @property
    def available(self) -> bool:
        return self._available and self.initialized

    @property
    def appliance_type(self) -> ErdApplianceType | None:
        return self._property_cache.get(ErdCode.APPLIANCE_TYPE)

    def translate_erd_code(self, erd_code: ErdCodeType) -> ErdCodeType:
        """
        Translates a code to it's native value or a string if it is not known.
        """
        return self._encoder.translate_code(erd_code)

    def decode_erd_value(self, erd_code: ErdCodeType, erd_value: str) -> Any:
        """
        Decode and ERD Code raw value into something useful.  If the erd_code is a string that
        cannot be resolved to a known ERD Code, the value will be treated as raw byte string.
        Unregistered ERD Codes will be translated as ints.

        :param erd_code: ErdCode or str, the ERD Code the value of which we want to decode
        :param erd_value: The raw ERD code value, usually a hex string without leading "0x"
        :return: The decoded value.
        """
        decoded_value = self._encoder.decode_value(erd_code, erd_value)
        is_serial = self.translate_erd_code(erd_code) == ErdCode.SERIAL_NUMBER
        _LOGGER.debug(
            "MAC:'%s', erd_code:'%s', value: '%s', decoded_value: '%s'",
            redact_identifier(self._mac_addr),
            erd_code,
            REDACTED if is_serial else erd_value,
            (
                redact_identifier(decoded_value)
                if is_serial and isinstance(decoded_value, str)
                else (REDACTED if is_serial else decoded_value)
            ),
        )
        return decoded_value

    def encode_erd_value(self, erd_code: ErdCodeType, value: Any) -> str:
        """
        Encode an ERD Code value as a hex string.
        Only ERD Codes registered with self.erd_encoders will processed.  Otherwise an error will be returned.

        :param erd_code: ErdCode or str, the ERD Code the value of which we want to decode
        :param value: The value to re-encode
        :return: The encoded value as a hex string
        """
        encoded_value = self._encoder.encode_value(erd_code, value)
        is_serial = self.translate_erd_code(erd_code) == ErdCode.SERIAL_NUMBER
        _LOGGER.debug(
            "MAC:'%s', erd_code:'%s', value: '%s', encoded_value: '%s'",
            redact_identifier(self._mac_addr),
            erd_code,
            (
                redact_identifier(value)
                if is_serial and isinstance(value, str)
                else (REDACTED if is_serial else value)
            ),
            REDACTED if is_serial else encoded_value,
        )
        return encoded_value

    def get_erd_value(self, erd_code: ErdCodeType) -> Any:
        """
        Get the value of a property represented by an ERD Code
        :param erd_code: ErdCode or str, The ERD code for the property to get
        :return: The current cached value of that ERD code
        """
        erd_code = self._encoder.translate_code(erd_code)
        return self._property_cache[erd_code]

    def get_raw_erd_value(self, erd_code: ErdCodeType) -> str | None:
        """
        Get the raw hex string last received for this ERD, or None if never received.

        Useful when a device uses an ERD hex code outside the semantics its upstream
        converter assumes (e.g. a standalone gas cooktop that reuses a hex code
        already registered for an oven/hood with different byte meaning). The raw
        cache lets the consumer decode the bytes against the actual device's schema
        instead of whatever shape the global converter produced.

        :param erd_code: ErdCode or str, the ERD code whose raw value we want
        :return: The raw hex string as received from the appliance, or None
        """
        erd_code = self._encoder.translate_code(erd_code)
        return self._raw_property_cache.get(erd_code)

    def get_erd_report_time(self, erd_code: ErdCodeType) -> str | None:
        """Get SmartHQ's report time for the value last received for this ERD.

        SmartHQ sends a time with every ERD value, and each ERD keeps its own
        time; cache replies (``async_request_update``) repeat it unchanged. It
        lets a consumer tell a new report from a repeat of the cached value,
        which ``EVENT_APPLIANCE_STATE_CHANGE`` can't show when the value is the
        same. For example, some fridges (such as PJE23BYWFS) report
        ``RESOURCE_CUMULATIVE_ENERGY`` (0xd007) as the energy used in the past
        hour rather than the running total GE's ERD spec describes, and two
        hours can use the same amount.

        Args:
            erd_code: The ERD code whose report time to get.

        Returns:
            The time string exactly as SmartHQ sent it (an ISO 8601 UTC
            timestamp such as ``2026-12-18T13:56:32.629Z``), or None if the
            last value for this ERD came without one.
        """
        erd_code = self._encoder.translate_code(erd_code)
        return self._erd_report_times.get(erd_code)

    def get_erd_code_class(self, erd_code: ErdCodeType) -> ErdCodeClass:
        """
        Get the classification for a given ErdCode
        """
        return self._encoder.get_code_class(erd_code)

    def get_erd_code_data_type(self, erd_code: ErdCodeType) -> ErdDataType:
        """
        Get the data type for a given ErdCode
        """
        return self._encoder.get_data_type(erd_code)

    def get_erd_code_options(
        self,
        erd_code: ErdCodeType,
        erd_property: str | None = None,
        **kwargs: Any,
    ) -> list[str] | None:
        """Get deduplicated stringified option labels for an enum ErdCode or sub-property, or None."""
        return self._encoder.get_erd_code_options(erd_code, erd_property=erd_property, **kwargs)

    async def async_set_erd_value(self, erd_code: ErdCodeType, value: Any):
        """
        Send a new erd value to the appliance.
        :param erd_code: The ERD code to update
        :param value: The new value to set
        """
        erd_value = self.encode_erd_value(erd_code, value)
        await self.client.async_set_erd_value(self, erd_code, erd_value)

    def update_erd_value(
        self, erd_code: ErdCodeType, erd_value: str, report_time: str | None = None
    ) -> bool:
        """Set the value of an ERD code, and its SmartHQ report time.

        Args:
            erd_code: The ERD code to update.
            erd_value: The new value, as returned by the appliance (usually a
                hex string).
            report_time: SmartHQ's report time for this value (see
                ``get_erd_report_time``), or None if it came without one.

        Returns:
            True if the state changed, False if no value changed.
        """
        erd_code = self._encoder.translate_code(erd_code)
        value = self.decode_erd_value(erd_code, erd_value)

        self._raw_property_cache[erd_code] = erd_value
        # A value without a time (e.g. the echo of our own setErd) must not
        # keep the previous value's time, or the pair would describe neither.
        if report_time is None:
            self._erd_report_times.pop(erd_code, None)
        else:
            self._erd_report_times[erd_code] = report_time

        old_value = self._property_cache.get(erd_code)

        try:
            state_changed = ((old_value is None) != (value is None)) or (old_value != value)
        except ValueError:
            _LOGGER.info('Unable to compare new and prior states.')
            state_changed = False

        if state_changed:
            if erd_code == ErdCode.SERIAL_NUMBER:
                display_value: Any = (
                    redact_identifier(value) if isinstance(value, str) else REDACTED
                )
            else:
                display_value = value
            _LOGGER.debug("Setting %s to %s", erd_code, display_value)
        self._property_cache[erd_code] = value

        return state_changed

    def update_erd_values(
        self,
        erd_values: dict[ErdCodeType, str],
        report_times: dict[ErdCodeType, str] | None = None,
    ) -> dict[ErdCodeType, Any]:
        """Set the values of one or more ERD codes at once.

        Args:
            erd_values: ERD codes and their new values as raw hex strings.
            report_times: ERD codes and SmartHQ's report times for those
                values (see ``get_erd_report_time``). Codes missing here have
                no report time.

        Returns:
            The ERD codes whose value changed, with their new decoded values.
        """
        translated_times = {
            self._encoder.translate_code(k): t for k, t in (report_times or {}).items()
        }
        state_changes = {
            self._encoder.translate_code(k): self.decode_erd_value(k, v)
            for k, v in erd_values.items()
            if self.update_erd_value(
                k, v, translated_times.get(self._encoder.translate_code(k))
            )
        }

        return state_changes
        
    def stringify_erd_value(self, value: Any, **kwargs: Any) -> str | None:
        """
        Stringifies a code value if possible.  If it can't be stringified, returns none.
        By default, enums are stringified using their title-cased name (after replacing 
        underscores)
        """
        return self._encoder.stringify_value(value, **kwargs)

    def boolify_erd_value(self, value: Any) -> bool | None:
        """
        Boolifies a code value if possible.  If it can't be boolified, returns none
        """

        try:
            if value is None:
                return None
            if isinstance(value, bool):
                return value

            boolify_op = getattr(value, "boolify", None)
            if callable(boolify_op):
                return value.boolify()
            else:
                return None
        except Exception:
            return None

    def to_diagnostic_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly diagnostic snapshot with redacted identifiers."""
        properties: dict[str, dict[str, Any]] = {}
        for code in sorted(self._property_cache, key=lambda c: c.name if isinstance(c, ErdCode) else c):
            key = code.name if isinstance(code, ErdCode) else code
            val = self._property_cache[code]
            raw = self._raw_property_cache.get(code)
            if code == ErdCode.SERIAL_NUMBER and isinstance(val, str):
                display_val: Any = redact_identifier(val)
                raw = None
            elif isinstance(val, enum.Enum):
                display_val = val.name
            elif isinstance(val, (str, int, float, bool)) or val is None:
                display_val = val
            else:
                display_val = repr(val)
            entry: dict[str, Any] = {"value": display_val}
            if raw is not None:
                entry["raw"] = raw
            report_time = self._erd_report_times.get(code)
            if report_time is not None:
                entry["time"] = report_time
            properties[key] = entry

        return {
            "mac_addr": redact_identifier(self.mac_addr),
            "appliance_type": self.appliance_type.name if self.appliance_type else None,
            "available": self.available,
            "initialized": self.initialized,
            "features": self.features,
            "properties": properties,
        }

    def __str__(self):
        appliance_type = self.appliance_type
        if appliance_type is None:
            appliance_type = 'Unknown Type'
        return f'{self.__class__.__name__}({redact_identifier(self.mac_addr)}) ({appliance_type})'

    def __format__(self, format_spec):
        return str(self).__format__(format_spec)

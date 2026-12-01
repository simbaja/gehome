from collections.abc import Iterable
import enum
import logging
import types
from typing import Any, Union, get_args, get_origin, get_type_hints

from .erd_configuration import ErdConfigurationEntry, _configuration
from .erd_codes import ErdCode, ErdCodeType
from .erd_code_class import ErdCodeClass
from .erd_data_type import ErdDataType
from .converters.primitives import erd_decode_bytes

_LOGGER = logging.getLogger(__name__)

class ErdEncoder:
    def __init__(self) -> None:
        super().__init__()
        self._registry: dict[ErdCodeType, ErdConfigurationEntry] = {k.erd_code: k for k in _configuration}

    def translate_code(self, erd_code: ErdCodeType) -> ErdCodeType:
        """
        Try to resolve an ERD codes from string to ErdCode if possible.  If an ErdCode
        object is passed in, it will be returned.
        :param erd_code: ErdCode or str
        :return: Either an ErdCode object matching the `erd_code` string, or, if resolution fails,
        the `erd_code` string itself.
        """
        if isinstance(erd_code, ErdCode):
            return erd_code

        try:
            return ErdCode[erd_code]
        except KeyError:
            pass

        try:
            return ErdCode(erd_code.lower())
        except ValueError:
            return erd_code

    def decode_value(self, erd_code: ErdCodeType, erd_value: str) -> Any:
        """
        Decode and ERD Code raw value into something useful.  If the erd_code is a string that
        cannot be resolved to a known ERD Code, the value will be treated as raw byte string.
        Unregistered ERD Codes will be translated as a byte string.

        :param erd_code: ErdCode or str, the ERD Code the value of which we want to decode
        :param erd_value: The raw ERD code value, usually a hex string without leading "0x"
        :return: The decoded value.
        """
        if erd_value == '':
            return None

        erd_code = self.translate_code(erd_code)

        if isinstance(erd_code, str):
            return erd_decode_bytes(erd_value)

        try:
            return self._registry[erd_code].erd_decode(erd_value)
        except KeyError:
            _LOGGER.debug("Unknown ERD Code '%s' and value '%s'",erd_code, erd_value)
            return erd_decode_bytes(erd_value)
        except ValueError:
            _LOGGER.error("Got ValueError %s - %s", erd_code, erd_value)
            return erd_decode_bytes(erd_value)
            
    def get_code_class(self, erd_code: ErdCodeType) -> ErdCodeClass:
        """
        Gets the code class for a given ErdCode.  Returns GENERAL if not
        available.
        """
        erd_code = self.translate_code(erd_code)
        if isinstance(erd_code, str):
            return ErdCodeClass.GENERAL
        
        try:
            return self._registry[erd_code].code_class
        except KeyError:
            return ErdCodeClass.GENERAL


    def get_data_type(self, erd_code: ErdCodeType) -> ErdDataType:
        """
        Gets the data typefor a given ErdCode.  Returns STRING if not
        available.
        """
        erd_code = self.translate_code(erd_code)
        if isinstance(erd_code, str):
            return ErdDataType.STRING
        
        try:
            return self._registry[erd_code].data_type
        except KeyError:
            return ErdDataType.STRING            

    def get_value_type(self, erd_code: ErdCodeType) -> type[Any] | None:
        """Get the decoded Python value type for a given ErdCode, if known."""
        erd_code = self.translate_code(erd_code)
        if isinstance(erd_code, str):
            return None

        try:
            return self._registry[erd_code].value_type
        except KeyError:
            return None

    def stringify_value(self, value: Any, **kwargs: Any) -> str | None:
        """Stringify a decoded ERD value, or return None if it cannot be formatted."""
        try:
            if value is None:
                return None

            stringify_op = getattr(value, "stringify", None)
            if callable(stringify_op):
                return value.stringify(**kwargs)
            if isinstance(value, enum.Enum):
                return value.name.replace("_", " ").title()
            return str(value)
        except (ValueError, KeyError):
            return None

    @staticmethod
    def _unwrap_optional(tp: Any) -> Any:
        origin = get_origin(tp)
        if origin is Union or origin is types.UnionType:
            non_none = [arg for arg in get_args(tp) if arg is not type(None)]
            return non_none[0] if len(non_none) == 1 else None
        return tp

    def _resolve_property_enum_type(self, root_type: type[Any], erd_property: str) -> type[enum.Enum] | None:
        if not erd_property:
            return None

        current_type: Any = self._unwrap_optional(root_type)
        for segment in erd_property.split("."):
            attr_name = segment.split("[", 1)[0]
            if not attr_name or current_type is None:
                return None

            try:
                hints = get_type_hints(current_type)
            except Exception:
                return None

            if attr_name not in hints:
                return None

            current_type = self._unwrap_optional(hints[attr_name])

        if isinstance(current_type, type) and issubclass(current_type, enum.Enum):
            return current_type
        return None

    def _format_enum_options(self, enum_values: Iterable[enum.Enum], **kwargs: Any) -> list[str]:
        options: list[str] = []
        seen: set[str] = set()
        for member in enum_values:
            label = self.stringify_value(member, **kwargs)
            if label is not None and label not in seen:
                seen.add(label)
                options.append(label)
        return options

    def get_erd_code_options(
        self,
        erd_code: ErdCodeType,
        erd_property: str | None = None,
        **kwargs: Any,
    ) -> list[str] | None:
        """Get deduplicated stringified option labels for an enum ErdCode or sub-property, or None."""
        if erd_property is not None:
            value_type = self.get_value_type(erd_code)
            if value_type is None:
                return None
            prop_enum = self._resolve_property_enum_type(value_type, erd_property)
            if prop_enum is None:
                return None
            return self._format_enum_options(prop_enum, **kwargs)

        erd_code = self.translate_code(erd_code)
        if isinstance(erd_code, str):
            return None

        try:
            enum_values = self._registry[erd_code].get_enum_values()
        except KeyError:
            return None

        if enum_values is None:
            return None

        return self._format_enum_options(enum_values, **kwargs)
    
    def encode_value(self, erd_code: ErdCodeType, value: Any) -> str:
        """
        Encode an ERD Code value as a hex string.
        Only ERD Codes registered with self.erd_encoders will processed.  Otherwise an error will be returned.

        :param erd_code: ErdCode or str, the ERD Code the value of which we want to decode
        :param value: The value to re-encode
        :return: The encoded value as a hex string
        """
        if value is None:
            return ''

        erd_code = self.translate_code(erd_code)

        try:
            return self._registry[erd_code].erd_encode(value)
        except KeyError:
            _LOGGER.error("Attempt to encode unregistered ERD code %s", erd_code)
            raise

    def can_decode(self, erd_code: ErdCodeType) -> bool:
        """ 
        Indicates whether an ERD Code can be decoded. If the code
        is not registered, defaults to true
        """

        erd_code = self.translate_code(erd_code)

        try:
            return self._registry[erd_code].can_decode
        except KeyError:
            return True

    def can_encode(self, erd_code: ErdCodeType) -> bool:
        """ 
        Indicates whether an ERD Code can be encoded. If the code
        is not registered, defaults to false
        """

        erd_code = self.translate_code(erd_code)

        try:
            return self._registry[erd_code].can_encode
        except KeyError:
            return False


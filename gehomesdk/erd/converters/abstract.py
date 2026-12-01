from abc import ABC, abstractmethod
from collections.abc import Iterable
import enum
from typing import Any, Generic, TypeVar, get_args

from gehomesdk.exception import GeSetErdNotAllowedError

from ..erd_codes import ErdCodeType

T = TypeVar('T')


class ErdValueConverter(Generic[T], ABC):
    def __init__(self, erd_code: ErdCodeType = "Unknown", can_decode: bool = True, can_encode: bool = True):
        self.erd_code = erd_code
        self._can_decode = can_decode
        self._can_encode = can_encode

    @property
    def value_type(self) -> type[Any] | None:
        """Return the concrete Python type decoded by this converter, if known."""
        for cls in type(self).__mro__:
            for base in getattr(cls, "__orig_bases__", ()):
                args = get_args(base)
                if args and not isinstance(args[0], TypeVar):
                    arg = args[0]
                    return arg if isinstance(arg, type) else None
        return None

    def get_enum_values(self) -> Iterable[enum.Enum] | None:
        """Return the ordered enum members this converter can decode to, if finite."""
        val_type = self.value_type
        if isinstance(val_type, type) and issubclass(val_type, enum.Enum):
            return list(val_type)
        return None

    @abstractmethod
    def erd_encode(self, value: T) -> str:
        pass
    @abstractmethod
    def erd_decode(self, value: str) -> T:
        pass
    @property
    def can_decode(self) -> bool:
        return self._can_decode
    @property
    def can_encode(self) -> bool:
        return self._can_encode

class ErdReadWriteConverter(ErdValueConverter[T], ABC):
    def __init__(self, erd_code: ErdCodeType = "Unknown"):
        super().__init__(erd_code, True, True)

class ErdReadOnlyConverter(ErdValueConverter[T]):
    def __init__(self, erd_code: ErdCodeType = "Unknown"):
        super().__init__(erd_code, True, False)
    def erd_encode(self, value: T) -> str:
        raise GeSetErdNotAllowedError(str(self.erd_code))

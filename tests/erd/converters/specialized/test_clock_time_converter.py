from datetime import time

import pytest

from gehomesdk.erd import ErdCode, ErdEncoder
from gehomesdk.erd.converters.specialized import ErdClockTimeConverter


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("000000", time(0, 0, 0)),
        ("0d1e2d", time(13, 30, 45)),
        ("173b3b", time(23, 59, 59)),
        ("ffffff", None),
        ("180000", None),
        ("003c00", None),
        ("", None),
        ("0102", None),
    ],
)
def test_clock_time_decode(raw: str, expected: time | None) -> None:
    encoder = ErdEncoder()
    assert encoder.decode_value(ErdCode.CLOCK_TIME, raw) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (time(0, 0, 0), "000000"),
        (time(13, 30, 45), "0d1e2d"),
        (time(23, 59, 59), "173b3b"),
        (None, ""),
    ],
)
def test_clock_time_encode(value: time | None, expected: str) -> None:
    encoder = ErdEncoder()
    assert encoder.encode_value(ErdCode.CLOCK_TIME, value) == expected


def test_clock_time_converter_direct() -> None:
    converter = ErdClockTimeConverter()
    assert converter.erd_decode("091500") == time(9, 21, 0)
    assert converter.erd_encode(time(9, 21, 0)) == "091500"
    assert converter.erd_encode(None) == "FFFFFF"

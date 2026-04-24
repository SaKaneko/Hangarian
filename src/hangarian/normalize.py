from __future__ import annotations

from typing import List, Sequence, Union

from .exceptions import InvalidBitVectorError

BitVectorInput = Union[int, bytes, str]

_BIT_LENGTH = 256
_BYTE_LENGTH = 32
_MAX_VALUE = 2 ** _BIT_LENGTH


def normalize_bit_vector(value: BitVectorInput) -> int:
    if isinstance(value, bool):
        raise InvalidBitVectorError("bool is not a supported bit vector input")

    if isinstance(value, int):
        return _normalize_int(value)

    if isinstance(value, bytes):
        return _normalize_bytes(value)

    if isinstance(value, str):
        return _normalize_str(value)

    raise InvalidBitVectorError("unsupported bit vector input type")


def normalize_bit_vectors(values: Sequence[BitVectorInput]) -> List[int]:
    return [normalize_bit_vector(value) for value in values]


def _normalize_int(value: int) -> int:
    if value < 0 or value >= _MAX_VALUE:
        raise InvalidBitVectorError("integer bit vector must be in range [0, 2**256)")
    return value


def _normalize_bytes(value: bytes) -> int:
    if len(value) != _BYTE_LENGTH:
        raise InvalidBitVectorError("byte bit vector must be exactly 32 bytes long")
    return int.from_bytes(value, byteorder="big", signed=False)


def _normalize_str(value: str) -> int:
    if len(value) == _BIT_LENGTH and set(value) <= {"0", "1"}:
        return int(value, 2)

    stripped = value[2:] if value.startswith(("0x", "0X")) else value
    if len(stripped) == 64:
        try:
            return int(stripped, 16)
        except ValueError as exc:
            raise InvalidBitVectorError("hexadecimal bit vector contains invalid characters") from exc

    raise InvalidBitVectorError("string bit vector must be 256-bit binary or 64-digit hexadecimal")

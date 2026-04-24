from __future__ import annotations

from typing import Union

from simhash256 import simhash256

from .exceptions import InvalidBitVectorError


def generate_simhash256(value: Union[str, bytes]) -> int:
    if isinstance(value, bytes):
        try:
            text = value.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InvalidBitVectorError("generate_simhash256() bytes input must be valid UTF-8") from exc
    elif isinstance(value, str):
        text = value
    else:
        raise InvalidBitVectorError("generate_simhash256() accepts str or bytes")

    return int(simhash256(text))

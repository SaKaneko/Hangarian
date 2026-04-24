from __future__ import annotations

from typing import Callable, Union

from simhash256 import hamming_distance, similarity

Number = Union[int, float]
CostFunction = Callable[[int, int], Number]


def simhash256_distance(left: int, right: int) -> int:
    return hamming_distance(left, right)


def simhash256_similarity(left: int, right: int) -> float:
    return similarity(left, right)

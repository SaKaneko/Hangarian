from __future__ import annotations

from dataclasses import dataclass
from typing import List, Union

Number = Union[int, float]


@dataclass(frozen=True)
class MatchPair:
    left_index: int
    right_index: int
    cost: Number


@dataclass(frozen=True)
class MatchResult:
    pairs: List[MatchPair]
    unmatched_left: List[int]
    unmatched_right: List[int]
    total_cost: Number

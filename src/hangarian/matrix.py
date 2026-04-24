from __future__ import annotations

from typing import List, Sequence, Tuple, Union

from .distance import CostFunction

Number = Union[int, float]


def build_cost_matrix(
    left: Sequence[int],
    right: Sequence[int],
    cost_fn: CostFunction,
) -> List[List[Number]]:
    return [
        [cost_fn(left_value, right_value) for right_value in right]
        for left_value in left
    ]


def augment_with_unmatch_cost(
    cost_matrix: Sequence[Sequence[Number]],
    unmatch_cost: Number,
) -> Tuple[List[List[Number]], int, int]:
    left_size = len(cost_matrix)
    right_size = len(cost_matrix[0]) if cost_matrix else 0
    total_size = left_size + right_size

    augmented = [[0 for _ in range(total_size)] for _ in range(total_size)]

    for row_index in range(left_size):
        for column_index in range(right_size):
            augmented[row_index][column_index] = cost_matrix[row_index][column_index]
        for column_index in range(right_size, total_size):
            augmented[row_index][column_index] = unmatch_cost

    for row_index in range(left_size, total_size):
        for column_index in range(right_size):
            augmented[row_index][column_index] = unmatch_cost

    return augmented, left_size, right_size

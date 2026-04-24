from __future__ import annotations

from typing import List, Optional, Sequence, Set, Union

from .distance import CostFunction, simhash256_distance, simhash256_similarity
from .hash import generate_simhash256
from .matrix import augment_with_unmatch_cost, build_cost_matrix
from .normalize import BitVectorInput, normalize_bit_vectors
from .result import MatchPair, MatchResult
from .solver import AssignmentSolver, ScipyAssignmentSolver

Number = Union[int, float]


def match_bit_vectors(
    left: Sequence[BitVectorInput],
    right: Sequence[BitVectorInput],
    *,
    unmatch_cost: Optional[Number] = None,
    similarity_threshold: Optional[float] = None,
    cost_fn: Optional[CostFunction] = None,
) -> MatchResult:
    normalized_left = normalize_bit_vectors(left)
    normalized_right = normalize_bit_vectors(right)

    if not normalized_left and not normalized_right:
        return MatchResult(pairs=[], unmatched_left=[], unmatched_right=[], total_cost=0)

    if not normalized_left:
        return MatchResult(
            pairs=[],
            unmatched_left=[],
            unmatched_right=list(range(len(normalized_right))),
            total_cost=0,
        )

    if not normalized_right:
        return MatchResult(
            pairs=[],
            unmatched_left=list(range(len(normalized_left))),
            unmatched_right=[],
            total_cost=0,
        )

    resolved_cost_fn = cost_fn or simhash256_distance
    solver = ScipyAssignmentSolver()
    cost_matrix = build_cost_matrix(normalized_left, normalized_right, resolved_cost_fn)

    if unmatch_cost is None:
        pairs, unmatched_left, unmatched_right = _solve_rectangular(
            normalized_left,
            normalized_right,
            cost_matrix,
            solver,
        )
    else:
        pairs, unmatched_left, unmatched_right = _solve_with_unmatch_cost(
            normalized_left,
            normalized_right,
            cost_matrix,
            unmatch_cost,
            solver,
        )

    if similarity_threshold is not None:
        pairs, unmatched_left, unmatched_right = _apply_similarity_threshold(
            normalized_left,
            normalized_right,
            pairs,
            unmatched_left,
            unmatched_right,
            similarity_threshold,
        )

    total_cost = sum(pair.cost for pair in pairs) if pairs else 0
    return MatchResult(
        pairs=pairs,
        unmatched_left=unmatched_left,
        unmatched_right=unmatched_right,
        total_cost=total_cost,
    )


def _solve_rectangular(
    left: Sequence[int],
    right: Sequence[int],
    cost_matrix: Sequence[Sequence[Number]],
    solver: AssignmentSolver,
) -> tuple[List[MatchPair], List[int], List[int]]:
    row_indices, column_indices = solver.solve(cost_matrix)
    matched_left = set()
    matched_right = set()
    pairs = []

    for row_index, column_index in zip(row_indices, column_indices):
        matched_left.add(row_index)
        matched_right.add(column_index)
        pairs.append(
            MatchPair(
                left_index=row_index,
                right_index=column_index,
                cost=cost_matrix[row_index][column_index],
            )
        )

    unmatched_left = sorted(set(range(len(left))) - matched_left)
    unmatched_right = sorted(set(range(len(right))) - matched_right)
    return pairs, unmatched_left, unmatched_right


def _solve_with_unmatch_cost(
    left: Sequence[int],
    right: Sequence[int],
    cost_matrix: Sequence[Sequence[Number]],
    unmatch_cost: Number,
    solver: AssignmentSolver,
) -> tuple[List[MatchPair], List[int], List[int]]:
    augmented_matrix, left_size, right_size = augment_with_unmatch_cost(cost_matrix, unmatch_cost)
    row_indices, column_indices = solver.solve(augmented_matrix)

    pairs = []
    unmatched_left = set()
    unmatched_right = set()

    for row_index, column_index in zip(row_indices, column_indices):
        if row_index < left_size and column_index < right_size:
            pairs.append(
                MatchPair(
                    left_index=row_index,
                    right_index=column_index,
                    cost=cost_matrix[row_index][column_index],
                )
            )
        elif row_index < left_size and column_index >= right_size:
            unmatched_left.add(row_index)
        elif row_index >= left_size and column_index < right_size:
            unmatched_right.add(column_index)

    return pairs, sorted(unmatched_left), sorted(unmatched_right)


def _apply_similarity_threshold(
    left: Sequence[int],
    right: Sequence[int],
    pairs: Sequence[MatchPair],
    unmatched_left: Sequence[int],
    unmatched_right: Sequence[int],
    similarity_threshold: float,
) -> tuple[List[MatchPair], List[int], List[int]]:
    kept_pairs = []
    rejected_left: Set[int] = set(unmatched_left)
    rejected_right: Set[int] = set(unmatched_right)

    for pair in pairs:
        score = simhash256_similarity(left[pair.left_index], right[pair.right_index])
        if score <= similarity_threshold:
            rejected_left.add(pair.left_index)
            rejected_right.add(pair.right_index)
            continue
        kept_pairs.append(pair)

    return kept_pairs, sorted(rejected_left), sorted(rejected_right)


__all__ = ["generate_simhash256", "match_bit_vectors"]

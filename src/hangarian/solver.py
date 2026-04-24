from __future__ import annotations

from typing import List, Protocol, Sequence, Tuple

from .exceptions import SolverUnavailableError


class AssignmentSolver(Protocol):
    def solve(self, cost_matrix: Sequence[Sequence[float]]) -> Tuple[List[int], List[int]]:
        ...


class ScipyAssignmentSolver:
    def solve(self, cost_matrix: Sequence[Sequence[float]]) -> Tuple[List[int], List[int]]:
        try:
            from scipy.optimize import linear_sum_assignment
        except ImportError as exc:
            raise SolverUnavailableError("scipy is required for assignment solving") from exc

        row_indices, column_indices = linear_sum_assignment(cost_matrix)
        return row_indices.tolist(), column_indices.tolist()

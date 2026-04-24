from __future__ import annotations

import unittest

from hangarian.solver import ScipyAssignmentSolver


class ScipyAssignmentSolverTests(unittest.TestCase):
    def test_solves_rectangular_cost_matrix(self) -> None:
        solver = ScipyAssignmentSolver()
        rows, columns = solver.solve([[1, 10], [10, 1], [5, 5]])
        self.assertEqual(list(zip(rows, columns)), [(0, 0), (1, 1)])


if __name__ == "__main__":
    unittest.main()

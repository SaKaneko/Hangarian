from __future__ import annotations

import unittest

from hangarian import MatchResult, generate_simhash256, match_bit_vectors
from hangarian.distance import simhash256_similarity
from hangarian.exceptions import InvalidBitVectorError


class MatchBitVectorsTests(unittest.TestCase):
    def test_returns_empty_result_for_both_empty_inputs(self) -> None:
        result = match_bit_vectors([], [])
        self.assertEqual(result, MatchResult(pairs=[], unmatched_left=[], unmatched_right=[], total_cost=0))

    def test_matches_identical_values(self) -> None:
        result = match_bit_vectors([0], [0])
        self.assertEqual(len(result.pairs), 1)
        self.assertEqual(result.pairs[0].left_index, 0)
        self.assertEqual(result.pairs[0].right_index, 0)
        self.assertEqual(result.pairs[0].cost, 0)
        self.assertEqual(result.unmatched_left, [])
        self.assertEqual(result.unmatched_right, [])
        self.assertEqual(result.total_cost, 0)

    def test_marks_extra_right_values_unmatched_without_unmatch_cost(self) -> None:
        result = match_bit_vectors([0], [0, 1])
        self.assertEqual([(pair.left_index, pair.right_index) for pair in result.pairs], [(0, 0)])
        self.assertEqual(result.unmatched_left, [])
        self.assertEqual(result.unmatched_right, [1])

    def test_can_leave_values_unmatched_with_unmatch_cost(self) -> None:
        left = [0, (1 << 256) - 1]
        right = [0, 0]
        result = match_bit_vectors(left, right, unmatch_cost=10)
        self.assertEqual([(pair.left_index, pair.right_index) for pair in result.pairs], [(0, 0)])
        self.assertEqual(result.unmatched_left, [1])
        self.assertEqual(result.unmatched_right, [1])
        self.assertEqual(result.total_cost, 0)

    def test_similarity_threshold_filters_pairs(self) -> None:
        result = match_bit_vectors([0], [(1 << 256) - 1], similarity_threshold=0.5)
        self.assertEqual(result.pairs, [])
        self.assertEqual(result.unmatched_left, [0])
        self.assertEqual(result.unmatched_right, [0])
        self.assertEqual(result.total_cost, 0)

    def test_similarity_threshold_rejects_equal_boundary(self) -> None:
        boundary = simhash256_similarity(0, 1)
        result = match_bit_vectors([0], [1], similarity_threshold=boundary)
        self.assertEqual(result.pairs, [])
        self.assertEqual(result.unmatched_left, [0])
        self.assertEqual(result.unmatched_right, [0])


class GenerateSimhashTests(unittest.TestCase):
    def test_generate_simhash256_accepts_str_and_bytes(self) -> None:
        self.assertEqual(generate_simhash256("alpha"), generate_simhash256(b"alpha"))

    def test_generate_simhash256_rejects_non_utf8_bytes(self) -> None:
        with self.assertRaises(InvalidBitVectorError):
            generate_simhash256(b"\xff\xfe")


if __name__ == "__main__":
    unittest.main()

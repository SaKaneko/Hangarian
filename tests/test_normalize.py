from __future__ import annotations

import unittest

from hangarian.exceptions import InvalidBitVectorError
from hangarian.normalize import normalize_bit_vector, normalize_bit_vectors


class NormalizeBitVectorTests(unittest.TestCase):
    def test_normalizes_int(self) -> None:
        self.assertEqual(normalize_bit_vector(7), 7)

    def test_normalizes_bytes(self) -> None:
        self.assertEqual(normalize_bit_vector(b"\x00" * 31 + b"\x01"), 1)

    def test_normalizes_binary_string(self) -> None:
        self.assertEqual(normalize_bit_vector("0" * 255 + "1"), 1)

    def test_normalizes_hex_string(self) -> None:
        self.assertEqual(normalize_bit_vector("0x" + "0" * 63 + "1"), 1)

    def test_normalize_bit_vectors_preserves_order(self) -> None:
        self.assertEqual(normalize_bit_vectors([1, "0x" + "0" * 63 + "2"]), [1, 2])

    def test_rejects_out_of_range_int(self) -> None:
        with self.assertRaises(InvalidBitVectorError):
            normalize_bit_vector(2 ** 256)

    def test_rejects_invalid_bytes_length(self) -> None:
        with self.assertRaises(InvalidBitVectorError):
            normalize_bit_vector(b"\x00")

    def test_rejects_invalid_string(self) -> None:
        with self.assertRaises(InvalidBitVectorError):
            normalize_bit_vector("xyz")

    def test_rejects_bool(self) -> None:
        with self.assertRaises(InvalidBitVectorError):
            normalize_bit_vector(True)


if __name__ == "__main__":
    unittest.main()

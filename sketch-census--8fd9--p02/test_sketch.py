import math
import unittest

from sketch import Sketch, digest_word


class RegisterSemantics(unittest.TestCase):
    def test_known_words(self):
        h = Sketch(10)
        # Six-bit index 5; suffixes 0100, 0001, 0000 yield ranks 2,4,5.
        for suffix, expected in [(4, 2), (1, 4), (0, 5), (8, 5)]:
            h.add_word(5 * 16 + suffix)
            self.assertEqual(h.registers[5], expected)
        self.assertEqual(sum(h.registers), 5)
        self.assertEqual(h.raw(), .709 * 64 ** 2 / (63 + 1/32))
        self.assertAlmostEqual(h.small()[0], 64 * math.log(64 / 63))

    def test_empty(self):
        h = Sketch(64)
        self.assertEqual(h.raw(), .709 * 64)
        self.assertEqual(h.small(), (0.0, "linear"))

    def test_paired_hash_projection(self):
        for width in (10, 12, 16):
            for key in (0, 1, 255, 1234567):
                word = digest_word(8, key)
                narrow, wide = Sketch(width), Sketch(64)
                narrow.add_digest(word)
                wide.add_digest(word)
                self.assertEqual(narrow.registers, bytearray(min(v, width-5) for v in wide.registers))

    def test_duplicate_storm_order_and_merge(self):
        whole, left, right = (Sketch(12) for _ in range(3))
        for key in range(128):
            whole.add_digest(digest_word(3, key))
        for key in list(range(100))[::-1] + [5] * 1000:
            left.add_digest(digest_word(3, key))
        for key in range(80, 128):
            right.add_digest(digest_word(3, key))
        left.merge(right)
        left.merge(right)
        self.assertEqual(left.registers, whole.registers)
        with self.assertRaises(ValueError):
            left.merge(Sketch(16))

    def test_maximum_and_word_bounds(self):
        h = Sketch(10)
        for index in range(64):
            h.add_word(index*16)
        self.assertEqual(h.raw(), .709 * 64 * 32)
        self.assertEqual(h.small(), (h.raw(), "raw"))
        before = bytes(h.registers)
        for word in range(1024):
            h.add_word(word)
        self.assertEqual(before, bytes(h.registers))
        for word in (-1,1024):
            with self.assertRaises(ValueError):
                h.add_word(word)

if __name__ == "__main__":
    unittest.main()

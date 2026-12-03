import itertools
import unittest
from burst import FRAME, SYMBOLS, decode, encode, sweep, trace

# A second codebook description. With point labels 001..111,000 in wire
# position order, truth tables of all affine Boolean functions form RM(1,3).
def affine_codebook():
    labels = (1, 2, 3, 4, 5, 6, 7, 0)
    return {sum((((slope & x).bit_count() % 2) ^ offset) << i
                for i, x in enumerate(labels))
            for slope in range(8) for offset in (0, 1)}


class StudyTests(unittest.TestCase):
    def test_every_received_byte_against_radius_one(self):
        book = affine_codebook()
        self.assertEqual({encode(n) for n in range(16)}, book)
        for n, mask in itertools.product(range(16), range(256)):
            v = encode(n) ^ mask
            nearby = [w for w in book if (w ^ v).bit_count() <= 1]
            answer = decode(v)
            if nearby:
                self.assertEqual([encode(answer.data)], nearby)
                self.assertEqual(answer.reported, "clean" if v in book else "corrected")
            else:
                self.assertEqual((answer.reported, answer.data), ("rejected", None))
            if mask.bit_count() <= 1:
                self.assertEqual(answer.data, n)
            if mask.bit_count() == 2:
                self.assertEqual(answer.reported, "rejected")
            if mask.bit_count() == 3:
                self.assertEqual(answer.reported, "corrected")
                self.assertNotEqual(answer.data, n)

    def test_independent_serialization_and_per_start_map(self):
        payload = (13, 2, 11, 4)
        for depth in (1, 2, 4):
            matrix = [[(encode(n) >> p) & 1 for p in range(8)] for n in payload]
            stream = []
            for group in range(0, len(matrix), depth):
                for column in zip(*matrix[group:group+depth]):
                    stream.extend(column)
            for row, outcomes in sweep(payload, depth):
                width = row["width"]
                for start, symbol in enumerate(outcomes):
                    stream_rx = [x ^ int(start <= t < start+width) for t, x in enumerate(stream)]
                    guesses = []
                    for group in range(0, len(stream_rx), 8*depth):
                        for r in range(depth):
                            v = sum(b << k for k, b in enumerate(stream_rx[group+r:group+8*depth:depth]))
                            words = [w for w in affine_codebook() if (v^w).bit_count() <= 1]
                            original = encode(payload[len(guesses)])
                            guesses.append("R" if not words else "G" if words == [original]
                                           else "S" if words == [v] else "M")
                    flags = set(guesses)
                    expected = ("R" if "R" in flags else "X" if {"S", "M"} <= flags
                                else "S" if "S" in flags else "M" if "M" in flags else "G")
                    self.assertEqual(symbol, expected)
                    info = trace(payload, depth, start, width)
                    self.assertEqual(info["outcome"], FRAME[SYMBOLS.index(expected)])
                self.assertEqual(sum(row[k] for k in FRAME), len(outcomes))
                self.assertEqual(sum(v for k, v in row.items() if k.startswith("word_")),
                                 len(payload) * len(outcomes))

    def test_six_bit_reversal_and_boundary(self):
        payload = (0, 1, 2, 3)
        self.assertEqual(trace(payload, 1, 0, 6)["outcome"], "rejected")
        two = trace(payload, 2, 0, 6)
        self.assertEqual(two["outcome"], "miscorrected_only")
        self.assertEqual(two["delivered_hex"], "1023")
        self.assertEqual(trace(payload, 1, 1, 4)["outcome"], "silent_only")
        self.assertEqual(trace(payload, 2, 15, 3)["outcome"], "recovered")
        for start, width in [(-1, 1), (31, 2), (0, 0)]:
            with self.assertRaises(ValueError):
                trace(payload, 1, start, width)
        with self.assertRaises(ValueError):
            trace(payload, 3, 0, 1)


if __name__ == "__main__":
    unittest.main()

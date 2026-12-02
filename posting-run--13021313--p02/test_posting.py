import random
import unittest

from posting import FORMATS, Index, encode


class PostingTests(unittest.TestCase):
    def test_oracle(self):
        rng = random.Random(42)
        for universe, width in [(1, 8), (9, 8), (301, 128), (4097, 2048)]:
            sets = [[], list(range(universe)), list(range(0, universe, 2)),
                    sorted(rng.sample(range(universe), universe // 13))]
            queries = [(0, universe), (universe, universe), (0, 0)]
            queries += [tuple(sorted(rng.sample(range(universe + 1), 2))) for _ in range(30)]
            for ids in sets:
                for codec in FORMATS:
                    index = Index(encode(ids, universe, width, codec))
                    for lo, hi in queries:
                        actual, work = index.read(lo, hi)
                        self.assertEqual(actual, [i for i in ids if lo <= i < hi])
                        self.assertLessEqual(work, index.payload_size)

    def test_known_hex(self):
        ids = [0, 7, 8, 127, 255]
        delta = Index(encode(ids, 256, 256, "gap"))
        self.assertEqual(delta.data[delta.base:].hex(), "010701778001")
        fill = Index(encode(range(64), 64, 64, "fill"))
        self.assertEqual(fill.data[fill.base:].hex(), "c7")
        raw = Index(encode([1, 8], 10, 256, "raw"))
        self.assertEqual(raw.data[raw.base:].hex(), "0201")

    def test_unaligned_tail_ranges(self):
        ids = [127, 128, 255, 256]
        for codec in FORMATS:
            idx = Index(encode(ids, 257, 128, codec))
            for lo, hi in [(127, 129), (128, 256), (255, 257), (256, 257)]:
                self.assertEqual(idx.read(lo, hi)[0], [i for i in ids if lo <= i < hi])

    def test_invalid_encoder_inputs(self):
        for ids in [[1, 1], [-1], [10], [2, 1]]:
            with self.assertRaises(ValueError):
                encode(ids, 10, 8, "raw")


if __name__ == "__main__":
    unittest.main()

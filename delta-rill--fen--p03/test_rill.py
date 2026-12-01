import itertools
import random
import unittest

import rill


class RillTests(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(rill.leb_bytes(624485).hex(), "e58e26")
        self.assertEqual(rill.read_leb(b"\xe5\x8e\x26", 0), (624485, 3))
        self.assertEqual(rill.rice_payload([38], 3), (b"\x0e", 0))
        self.assertEqual(rill.BitReader(b"\x0e", 0).rice(3), 38)
        self.assertEqual(rill.encode([1,1,2,4], "rice", 3)[0].hex(),
                         "44524c3101000000040000000000000001000300a4")

    def test_optimal_parameter(self):
        for values in itertools.product(range(5), repeat=3):
            costs = [sum(k + 1 + (x >> k) for x in values) for k in range(64)]
            self.assertEqual(rill.best_parameter(values), (costs.index(min(costs)), min(costs)))

    def test_roundtrip(self):
        rng = random.Random(9)
        cases = [[], [0], [rill.LIMIT], [0, rill.LIMIT], [1,1,1,1],
                 list(itertools.accumulate(rng.randrange(2**40) for _ in range(97)))]
        for values, codec, block in itertools.product(cases, rill.CODECS, (1, 3, 32, 4096)):
            data, budget = rill.encode(values, codec, block)
            self.assertEqual(values, rill.decode(data))
            self.assertEqual(len(data), budget.total_bytes)

    def test_invalid_inputs(self):
        for bad in [[-1], [1,0], [1<<64]]:
            with self.assertRaises(ValueError):
                rill.encode(bad)

    def test_damaged_files(self):
        for codec in rill.CODECS:
            data, _ = rill.encode([0,1,3,4], codec, 2)
            for stop in range(len(data)):
                with self.assertRaises(ValueError):
                    rill.decode(data[:stop])
            with self.assertRaises(ValueError):
                rill.decode(data+b"x")
        data, _ = rill.encode([0,0], "rice")
        with self.assertRaises(ValueError):
            rill.decode(data[:-1] + b"\x81")
        head, _ = rill.encode([rill.LIMIT, rill.LIMIT], "leb")
        for payload in [b"\x01", b"\x80\x00", b"\xff"*9+b"\x02"]:
            with self.assertRaises(ValueError):
                rill.decode(head[:-1]+payload)


if __name__ == "__main__":
    unittest.main()

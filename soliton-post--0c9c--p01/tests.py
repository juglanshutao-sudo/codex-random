import hashlib
import itertools
import unittest
from fountain import MODES, cdf, encode, indices, peel, rank_of, receive, split_data


class Tests(unittest.TestCase):
    def test_full_rank_stall(self):
        rows = [(3, 7), (5, 4), (7, 1)]
        report, data = receive(rows, 3, 1, 3, "")
        self.assertEqual((report["rank"], report["status"], data), (3, "peel_stall", None))

    def test_column_rank_by_exhaustive_kernel(self):
        for k in (1,2,3):
            for rows in itertools.combinations(range(1, 2**k), k):
                kernel = sum(all((r & v).bit_count() % 2 == 0 for r in rows)
                             for v in range(2**k))
                self.assertEqual(rank_of([(r,0) for r in rows]), k-kernel.bit_length()+1)

    def test_payloads(self):
        for data in (b"", b"\0", bytes(range(255)) + b"\0\0"):
            for k in (1, 8, 64):
                w, parts = split_data(data, k)
                rows = [encode(parts, "cycle", 1, i) for i in range(k)]
                report, decoded = receive(rows[::-1] + rows[:1], k, w, len(data),
                                          hashlib.sha256(data).hexdigest())
                self.assertEqual((decoded, report["status"]), (data,"verified"))

    def test_distribution(self):
        for k in (1,2,8,64):
            for mode in MODES:
                curve = cdf(k, mode)
                self.assertEqual(max(curve), 1.)
                self.assertEqual(curve, sorted(curve))
                for i in range(40):
                    ids = indices(k, mode, 14, i)
                    self.assertTrue(0 < len(ids) == len(set(ids)) <= k)

    def test_hybrid_with_multiple_rhs_bytes(self):
        for k in (2,3,4):
            parts = [((i*17) << 8) | (i*53&255) for i in range(k)]
            source = b"".join(value.to_bytes(2,"big") for value in parts)
            digest = hashlib.sha256(source).hexdigest()
            for masks in itertools.combinations(range(1,2**k), k):
                rows = []
                for mask in masks:
                    value = 0
                    for i in range(k):
                        if mask & (1<<i):
                            value ^= parts[i]
                    rows.append((mask,value))
                report, decoded = receive(rows,k,2,len(source),digest,"hybrid")
                kernel = sum(all((mask & v).bit_count() % 2 == 0 for mask in masks)
                             for v in range(2**k))
                self.assertEqual(decoded, source if kernel == 1 else None)
                self.assertEqual(report["rank"], k-kernel.bit_length()+1)

    def test_inconsistent_duplicate(self):
        with self.assertRaisesRegex(ValueError, "contradictory"):
            peel([(1,0),(1,1)], 1)

    def test_digest(self):
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            receive([(1,1)], 1, 1, 1, "0"*64)


if __name__ == "__main__":
    unittest.main()

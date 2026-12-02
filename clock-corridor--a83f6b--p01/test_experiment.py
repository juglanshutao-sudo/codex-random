import tempfile
import unittest
from pathlib import Path
from experiment import observe, read_trace, nearest_rank, paired_ratio


class ExperimentTests(unittest.TestCase):
    def test_one_probe_and_prefixes(self):
        records = observe("Q", 1007)
        self.assertEqual([r["probes"] for r in records], [1, 8, 32, 128])
        first = records[0]
        self.assertEqual(first["intersection"], first["minimum_rtt"])
        self.assertEqual(first["intersection"], first["median_midpoint"])
        for record in records:
            self.assertLessEqual(record["lower"], record["truth"])
            self.assertGreaterEqual(record["upper"], record["truth"])

    def test_rank_and_paired_resampling(self):
        self.assertEqual(nearest_rank(list(range(1, 101)), 0.95), 95)
        rows = [dict(truth=0, intersection=i, minimum_rtt=2*i) for i in range(1,50)]
        result = paired_ratio(rows)
        self.assertEqual([result[k] for k in ("ratio", "lower95", "upper95")], [0.5]*3)

    def test_malformed_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            for body in ("t1,t2,t3,t4\n1,2,3\n", "t1,t2,t3,t4\n1,2,x,4\n",
                         "foo,t2,t3,t4\n1,2,3,4\n"):
                path.write_text(body)
                with self.assertRaises(ValueError):
                    read_trace(path)

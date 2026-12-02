import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ProtocolReporting(unittest.TestCase):
    def test_single_salt_run_is_exploratory(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "bloom_orchard.py", "study", "--output", directory,
                            "--seeds", "1", "--queries", "1"], capture_output=True, check=True)
            claims = json.loads((Path(directory) / "claims.json").read_text())
        self.assertEqual(claims.get("design"), "exploratory")
        self.assertIsNone(claims["H2"]["paired_95pct_interval_pp"])
        self.assertIsNone(claims["H2"]["supported"])

    def test_traffic_endpoints_with_fixed_hash_partition(self):
        from traffic import mixture, stratum_counts
        from orchard import Filter, Layout, positions
        layout = Layout(32, 8, 2, "skew")
        # Pre-fill only the hot block. All cold blocks are empty.
        filt = Filter(layout)
        filt.add(range(8))
        hot = (0,) * 8
        cold = (2**64 - 1,) * 8
        counts = stratum_counts(layout, filt, [hot, cold, cold])
        self.assertEqual(counts, [(1, 1), (0, 2)])
        self.assertEqual(mixture(counts, 0.25), 0.25)
        self.assertTrue(filt.contains(positions(layout, hot)))

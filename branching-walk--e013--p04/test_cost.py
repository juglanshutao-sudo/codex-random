import csv
import gzip
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

from cost import SAMPLERS, traced
from cost_audit import cost_audit, queries
from replay import TraceChoices

ROOT = Path(__file__).resolve().parent


class CostTest(unittest.TestCase):
    def test_query_boundaries(self):
        for method, cost_at_7, cost_at_8 in (("growth", 28, 32), ("skip_back", 22, 25)):
            sampler = SAMPLERS[method]
            full, checks = traced(sampler, 7, TraceChoices("ENNWWSE"))
            self.assertEqual((full.weight, checks), (2916, cost_at_7))
            trap, checks = traced(sampler, 8, TraceChoices("ENNWWSE"))
            self.assertEqual((trap.outcome, trap.weight, checks), ("trap", 0, cost_at_8))
        hit, checks = traced(SAMPLERS["blind"], 4, TraceChoices("ENWS"))
        self.assertEqual((hit.outcome, checks), ("collision", 4))
        for name, sampler in SAMPLERS.items():
            empty, checks = traced(sampler, 0, TraceChoices(""))
            self.assertEqual((empty.weight, checks, queries(name, 0, "success")), (1, 0, 0))

    def test_skip_back_preserves_path_for_shared_draws(self):
        for n in (3, 8, 14, 24):
            for seed in range(50):
                a, ca = traced(SAMPLERS["growth"], n, random.Random(seed))
                b, cb = traced(SAMPLERS["skip_back"], n, random.Random(seed))
                self.assertEqual(a, b)
                self.assertLess(cb, ca)
                self.assertEqual(ca, queries("growth", a.accepted_steps, a.outcome))
                self.assertEqual(cb, queries("skip_back", b.accepted_steps, b.outcome))

    def test_changing_measured_queries_breaks_independent_check(self):
        source = ROOT/"evidence/v3"
        with TemporaryDirectory(dir=ROOT) as name:
            folder = Path(name)
            for file in ("cost-results.json", "cost-blocks.csv"):
                (folder/file).symlink_to(source/file)
            with gzip.open(source/"cost-attempts.csv.gz", "rt") as src:
                reader = csv.DictReader(src)
                row = next(reader)
            row["queries"] = str(int(row["queries"])+1)
            with gzip.open(folder/"cost-attempts.csv.gz", "wt", newline="") as out:
                wr = csv.DictWriter(out, fieldnames=reader.fieldnames)
                wr.writeheader()
                wr.writerow(row)
            with self.assertRaisesRegex(ValueError, "queries mismatch"):
                cost_audit(folder)


if __name__ == "__main__":
    unittest.main()

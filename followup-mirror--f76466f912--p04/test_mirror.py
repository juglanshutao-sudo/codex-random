import csv
import io
import random
import unittest
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction as F
from itertools import product, combinations_with_replacement
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from mirror import read_observations, steps, summarize
from study import CENSOR, EVENT, MODES, exact_curve, population, run_study


class MirrorTest(unittest.TestCase):
    def test_witness(self):
        r = summarize(read_observations(Path("examples/mixed.csv")))
        self.assertEqual((r["corrected_median"], r["flipped_median"]), (1, None))
        self.assertEqual(r["rows"][-1]["corrected"], F(1,2))

    def test_degenerate_and_no_mixed_ties(self):
        for statuses, expected in [("EEE", None), ("CCC", 3)]:
            r = summarize([(3,s) for s in statuses])
            self.assertEqual(r["corrected_median"], expected)
        sample = [(0,"C"),(2,"E"),(2,"E"),(4,"C")]
        self.assertTrue(all(r.corrected == r.flipped for r in steps(Counter(sample))))
        self.assertEqual(summarize(sample), summarize(sample[::-1]))

    def test_all_six_type_cohorts_to_size_six(self):
        types = list(product(range(3), "EC"))
        for n in range(1,7):
            for members in combinations_with_replacement(types,n):
                for row in steps(Counter(members)):
                    tail = F(sum(t > row.time for t,_ in members),n)
                    self.assertEqual(tail,row.corrected*row.event_survival)
                    self.assertLessEqual(row.corrected,row.flipped)

    def test_inputs(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"sample.csv"
            for contents in ("time,status\n", "time,status\n1,0\n", "id,time,status\n",
                             "time,status\n2,E,a\n", "time,status\n-3,E\n", "time,status\nnan,E\n"):
                path.write_text(contents)
                with self.assertRaises(ValueError):
                    read_observations(path)

    def test_exact_recovery_with_support_and_margins(self):
        for event, censor, width in product(EVENT, CENSOR, (1,3)):
            base = population(event, censor, width, "independent")
            for row in exact_curve(base):
                if row["censor_risk"]:
                    self.assertEqual(row["G"],row["G_truth"])
            for mode in MODES:
                pairs = population(event,censor,width,mode)
                self.assertEqual(len(pairs),1000)
                for dim in (0,1):
                    self.assertEqual(Counter(p[dim] for p in base),Counter(p[dim] for p in pairs))

    def test_study_replay(self):
        with TemporaryDirectory() as directory:
            args = SimpleNamespace(event=["standard"], censor=["extended"], width=[1], mode=["negative"],
                                   n=7, reps=6, seed=29, out=Path(directory)/"A")
            with redirect_stdout(io.StringIO()):
                run_study(args)
                with self.assertRaises(ValueError):
                    run_study(args)
                first=args.out
                args.out=Path(directory)/"B"
                run_study(args)
            for path in first.iterdir():
                self.assertEqual(path.read_bytes(), (args.out/path.name).read_bytes())
            with (args.out/"replicates.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),6)


if __name__ == "__main__":
    unittest.main()

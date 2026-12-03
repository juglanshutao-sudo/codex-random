import csv
import gzip
from pathlib import Path
import unittest

import numpy as np

from sensitivity import audit, ERROR_CUTS, ESS_CUTS
from study import Cell, grid, trial


class SensitivityTests(unittest.TestCase):
    def test_strict_error_and_inclusive_ess_edges(self):
        cell = grid()[46]
        rows = trial(cell, 0, 617)
        # At the largest ESS cut the boundary still passes. k is strictly below its threshold.
        rows[0].update(ess=.98, k=0., raw_region=.55)
        results = [r for r in audit("artificial", [cell], rows, 1)
                   if (r["arm"], r["method"], r["observable"]) == ("base", "raw", "region")]
        self.assertTrue(all(r["pass_num"] == 1 for r in results))
        self.assertEqual([r["silent_num"] for r in results if r["ess_cut"]==.98], [1,1,1,1,0,0])
        cell = grid()[55]
        rows = trial(cell, 0, 617)
        # This cell has a double-precision smooth truth of exactly 0.5.
        cell = Cell(cell.id, "edge", .001, 0., 0., 1024)
        rows[0].update(ess=.5, k=0., raw_smooth=.625)
        from unittest.mock import patch
        with patch("sensitivity.ERROR_CUTS", (.125,)):
            tested = next(r for r in audit("edge", [cell], rows, 1)
                          if (r["arm"], r["method"], r["observable"], r["ess_cut"]) ==
                          ("base", "raw", "smooth", .5))
        self.assertEqual((tested["pass_num"], tested["bad_num"]), (1,0))

    def test_frozen_thresholds_match_every_standard_row(self):
        with gzip.open("results/threshold-audit/audit.csv.gz", "rt") as fp:
            selected = {(r["archive"],r["cell"],r["arm"],r["method"],r["observable"]):r
                        for r in csv.DictReader(fp)
                        if float(r["error_cut"]) == .075 and float(r["ess_cut"]) == .5}
        self.assertEqual(len(selected), 58*2*3*2)
        for name in ("weak-mode", "study"):
            with (Path("results")/name/"summary.csv").open() as fp:
                for row in csv.DictReader(fp):
                    if row["arm"] == "direct":
                        continue
                    actual = selected[name,row["cell"],row["arm"],row["method"],row["obs"]]
                    for old,new in (("bad","bad"),("pass","pass"),("silent","silent"),
                                    ("indeterminate","indeterminate"),("bad_given_pass","bad_pass"),
                                    ("bad_given_nohit","bad_nohit"),("sensitivity","sensitivity")):
                        for suffix in ("","_num","_den","_lo","_hi"):
                            self.assertEqual(row[old+suffix],actual[new+suffix])

    def test_all_audit_keys_and_monotonic_counts(self):
        cells = [grid()[46], grid()[54]]
        rows = [r for c in cells for rep in range(12) for r in trial(c,rep,314)]
        np.random.default_rng(11).shuffle(rows)
        values = list(audit("probe", cells, rows, 12))
        keys = {(r["cell"],r["arm"],r["method"],r["observable"],r["error_cut"],r["ess_cut"]):r
                for r in values}
        self.assertEqual(len(keys),len(cells)*2*3*2*len(ERROR_CUTS)*len(ESS_CUTS))
        for cell in cells:
            for e in ERROR_CUTS:
                counts=[keys[cell.id,"base","raw","region",e,f]["silent_num"] for f in ESS_CUTS]
                self.assertEqual(counts, sorted(counts,reverse=True))
        row=keys[54,"base","raw","region",.075,.5]
        self.assertEqual(row["indeterminate_num"],12)
        self.assertEqual(row["pass_num"],0)
        self.assertIsNone(row["bad_pass"])

import csv
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ordered_match import optimal_pairs, station_assignments
from spectrum import DATA, reconcile


def exhaustive(spectra, bulk, tolerance):
    """Enumerate both ordered index subsets directly, without using the matcher."""
    for size in reversed(range(min(len(spectra),len(bulk)) + 1)):
        options = []
        for left in combinations(range(len(spectra)), size):
            for right in combinations(range(len(bulk)), size):
                offsets = [abs(spectra[i] - bulk[j]) for i,j in zip(left,right)]
                if all(d <= tolerance for d in offsets):
                    options.append((sum(offsets), tuple(zip(left,right))))
        if options:
            lowest = min(x[0] for x in options)
            winners = [p for cost, p in options if cost == lowest]
            selected = min(winners, key=lambda p: p[::-1])
            return list(selected), lowest, len(winners) > 1


class OrderedMatching(unittest.TestCase):
    def test_exhaustive_short_sequences(self):
        sequences = [seq for size in range(7) for seq in combinations(range(6),size)]
        for left in sequences:
            for right in sequences:
                for tolerance in range(6):
                    self.assertEqual(optimal_pairs(left,right,tolerance), exhaustive(left,right,tolerance),
                                     (left,right,tolerance))

    def test_tie_and_global_conflict(self):
        dt = datetime(2023,1,1,tzinfo=timezone.utc)
        tick = timedelta(microseconds=1)
        obs = {("A", dt):[25], ("B",dt):[25], ("B",dt+2*tick):[25]}
        pub = {"WVHT_m":2, "DPD_s":10, "APD_s":10}
        met = {"A": {dt-tick:pub, dt+tick:pub}, "B":{dt+tick:pub}}
        times = {s:sorted(r) for s,r in met.items()}
        assign, stats = station_assignments(obs,times,.000001)
        rows, _ = reconcile([(.1,.01)], obs, met, .000001, (.02,.05,.1), assign)
        self.assertTrue(stats["A"]["multiple_optimal_pair_sets"])
        self.assertTrue(stats["B"]["multiple_optimal_pair_sets"])
        self.assertEqual(rows[0]["bulk_minus_spectrum_s"], -.000001)
        self.assertIn("|", rows[0]["nearest_candidates_utc"])
        self.assertEqual(rows[-1]["issues"], "ONE_TO_ONE_CONFLICT")
        self.assertEqual(rows[-1]["nearest_candidates_utc"],rows[1]["bulk_utc"])
        self.assertEqual([r["uses_of_bulk"] for r in rows if "bulk_utc" in r],[1,1])

    def test_two_real_archives_through_cli(self):
        with tempfile.TemporaryDirectory() as d:
            for year, window, n, lag in [(2005,0,45,0), (2023,2400,12,28800)]:
                out = Path(d)/str(year)
                cmd = [sys.executable, str(DATA.parent/"spectrum.py"),"--strategy","ordered","--time-seconds",str(window),
                       "--spectra", str(DATA/f"ndbc_46042_{year}_spectra.csv"),"--bulk",str(DATA/f"ndbc_46042_{year}_stdmet.csv"),
                       "--out",str(out)]
                proc = subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(proc.returncode,0,proc.stderr)
                with (out/"observations.csv").open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len({r["bulk_utc"] for r in rows}),n)
                self.assertTrue(all(r["uses_of_bulk"]=="1" for r in rows))
                meta = json.loads((out/"summary.json").read_text())
                self.assertEqual(meta["station_assignments"]["46042"],
                                 {"matched":n, "total_absolute_offset_s":lag, "multiple_optimal_pair_sets":False})
                if year == 2023:
                    self.assertTrue(all(r["bulk_minus_spectrum_s"]=="2400.0" for r in rows))
                    self.assertEqual(meta["counts"]["within"],12)

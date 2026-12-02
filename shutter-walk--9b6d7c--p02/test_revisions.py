import csv
import gzip
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_revisions import independent_risk_gap
from model import Camera, stream_seed, theory


class ReviewTests(unittest.TestCase):
    def test_full_range_seed_partition(self):
        boundary = 2**64
        labels = list(range(-64,64)) + list(range(boundary-8,boundary+8))
        mapped = {stream_seed(i) for i in labels}
        self.assertEqual(len(mapped),len(labels))
        self.assertTrue(all(i >= 0 for i in mapped))
        self.assertEqual(stream_seed(boundary-1), boundary-1)

    def test_signed_cli_and_per_track_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            def raw_from_run(seed, rep, name):
                out = Path(tmp)/name
                subprocess.run([sys.executable,"-B","shutter_walk.py","run","--seed",str(seed),
                                "--replicates",str(rep),"--out",str(out)],capture_output=True,check=True)
                with gzip.open(out/"tracks.csv.gz","rt") as f:
                    return list(csv.DictReader(f))
            rows = raw_from_run(-2,5,"all")
            self.assertEqual(len({r["one"] for r in rows}),5)
            for row in rows:
                seed = int(row["seed"])
                self.assertEqual(raw_from_run(seed,2,str(seed))[0]["cve"],row["cve"])

    def test_precision_against_independent_decimal(self):
        for frames in (3,4,9,65):
            for d in (0., 1e-15, 1., 1e12):
                for sigma in (0., 1e4, 1e8, 1e12):
                    for dt,tau in [(1.,0.), (1.,1.), (1e-15,1e-15)]:
                        cam = Camera(d,dt,tau,sigma,frames)
                        want = independent_risk_gap(cam)
                        got = theory(cam)["mse_gap_exact"]
                        self.assertTrue(math.isclose(want,got,rel_tol=2e-15,abs_tol=1e-100),
                                        (cam,want,got))

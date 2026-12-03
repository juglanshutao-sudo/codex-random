import csv
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from audit import audit
from study import invert, sweep


def read_csv(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class ReviewRegressions(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path("examples/study.json").read_text())
        self.cfg.update(frequencies_hz={"first":3430, "last":3430, "step":1},
                        replicates=1, terminations={"absorber":[.25,-.30]})
        self.cfg["layouts_m"] = {"staggered": self.cfg["layouts_m"]["staggered"]}
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def test_rank_and_frequency_mask_are_consistent(self):
        for speed, target in [(343, 0), (343/(1+5e-12), 1)]:
            self.cfg["sound_speed_m_s"] = speed
            sweep(self.cfg, self.out)
            rows = read_csv(self.out/"coverage.csv")
            self.assertTrue(all(int(r["near_fixed_bins"]) == target for r in rows))
            audit(self.out)

    def test_invalid_denominator_through_csv(self):
        records = []
        expected = []
        x = np.asarray(self.cfg["layouts_m"]["staggered"])
        for f, small_a in [(3430.01, 1e-6), (3430.000001, .01)]:
            z = np.exp(2j*np.pi*f*x/343)
            for a in (0, small_a):
                p = z.conj() + a*z
                row = dict(layout="staggered", frequency_hz=f)
                for i, v in enumerate(p, start=1):
                    row.update({f"p{i}_real": v.real, f"p{i}_imag": v.imag})
                records.append(row)
                expected.extend([a]*3)
        write_csv(self.out/"outgoing.csv", records)
        invert(self.cfg, self.out/"outgoing.csv", self.out/"estimates.csv")
        rows = read_csv(self.out/"estimates.csv")
        for r, a in zip(rows, expected, strict=True):
            if a:
                v = complex(float(r["R_real"]), float(r["R_imag"]))
                self.assertLess(abs(v*a-1), .001)
            else:
                self.assertEqual((r["status"],r["R_real"],r["alpha"]), ("no_incident_wave","",""))

    def test_corrupted_primary_statistics_rejected(self):
        self.cfg["sound_speed_m_s"] = 343/(1+5e-12)
        sweep(self.cfg, self.out)
        path = self.out/"coverage.csv"
        rows = read_csv(path)
        for column in ("near_fixed_bins", "near_fixed_median_of_p95", "singular_bins"):
            altered = [r.copy() for r in rows]
            altered[0][column] = "999"
            write_csv(path, altered)
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, column):
                audit(self.out)
        write_csv(path, rows[1:]+[rows[1]])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            audit(self.out)

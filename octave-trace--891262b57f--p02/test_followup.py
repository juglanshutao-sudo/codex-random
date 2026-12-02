import csv
import gzip
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

from diagnostics import MIXED_ORDERS, ODD_ORDERS, equal_support
from pitch import RATE
from shifts import REFERENCE_MODEL, components, digest, load_models

DATA = Path(__file__).resolve().parent/"evidence"


class DiagnosticsTests(unittest.TestCase):
    def test_common_range_and_nyquist_boundary(self):
        for orders in (MIXED_ORDERS,ODD_ORDERS):
            self.assertEqual((len(orders),min(orders),max(orders),sum(orders)),(4,1,7,16))
        limit = RATE / (4*7.33)
        self.assertTrue(equal_support(limit-1e-5))
        self.assertFalse(equal_support(limit+1e-5))

    def test_diagnostic_rows_link_to_original_support_and_probability(self):
        report = json.loads((DATA/"diagnostics/diagnostics.json").read_text())["comparisons"]
        errors = {n: np.full((1920,9),np.nan) for n in ("ordinary","joint","matched_mixed","matched_odd")}
        with gzip.open(DATA/"diagnostics/diagnostic-frames.csv.gz","rt") as a, gzip.open(DATA/"main/frames.csv.gz","rt") as b:
            for ra, rb in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
                i,j = int(ra["clip_id"]), (int(ra["end_ms"])-64)//10
                for k in ("clip_id","end_ms","event","family"):
                    self.assertEqual(ra[k],rb[k])
                self.assertAlmostEqual(float(ra["p_ordinary"]),float(rb["p_all"]),places=8)
                supported = equal_support(float(rb["estimate_hz"]))
                self.assertEqual(supported,bool(int(ra["support_1_to_7"])))
                for name,e in errors.items():
                    p = ra["p_"+name]
                    self.assertEqual(p=="",name.startswith("matched") and not supported)
                    if p:
                        e[i,j] = (float(p)-int(ra["event"]))**2
        for result in report.values():
            for key in ("reference","challenger"):
                e = errors[result[key]]
                keep = np.isfinite(e).any(axis=1)
                self.assertEqual(keep.sum(),result["clips"])
                self.assertEqual(np.isfinite(e).sum(),result["frames"])
                self.assertAlmostEqual(np.nanmean(e[keep],axis=1).mean(),result[key+"_brier"],places=8)


class ShiftTests(unittest.TestCase):
    def test_noise_pair_rms_and_spectrum(self):
        clean,noises = components("formant",2,10,-18,1)
        white,pink = noises
        np.testing.assert_allclose([np.mean(n**2) for n in noises],1,atol=1e-13)
        self.assertAlmostEqual(np.mean(pink),0,places=13)
        spectrum_ratio = np.abs(np.fft.rfft(pink)[1:]/np.fft.rfft(white)[1:])
        np.testing.assert_allclose(spectrum_ratio/spectrum_ratio[0],1/np.sqrt(np.arange(1,len(spectrum_ratio)+1)))
        for tone in clean:
            for n in noises:
                added = n*np.sqrt(np.mean(tone**2))*10**(-10/20)
                self.assertAlmostEqual(10*np.log10(np.mean(tone**2)/np.mean(added**2)),10,places=10)

    def test_frozen_identity_and_tamper(self):
        _,ids = load_models(DATA/"frozen")
        self.assertEqual(ids["odd"],digest(REFERENCE_MODEL))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"copied"
            shutil.copytree(DATA/"frozen",path)
            with (path/"ordinary.json").open("a") as f:
                f.write(" ")
            with self.assertRaisesRegex(ValueError,"digest"):
                load_models(path)

    def test_shift_scores_and_pair_coverage(self):
        result = json.loads((DATA/"shifts/shifts.json").read_text())
        cells = {}
        with gzip.open(DATA/"shifts/shift-frames.csv.gz","rt") as fh:
            for r in csv.DictReader(fh):
                ratio = float(r["estimate_hz"])/float(r["f0"])
                edge = 2**(50/1200)
                event = int(2/edge < ratio < 2*edge or 0.5/edge < ratio < 0.5*edge)
                self.assertEqual(int(r["event"]),event)
                error = [(float(r["p_"+m])-event)**2 for m in ("ordinary","odd")]
                key=(r["condition"],int(r["unit_id"]))
                cells.setdefault(key,[]).append(error)
        self.assertEqual(len(cells),576*4)
        for label,s in result["conditions"].items():
            group = np.array([cells[label,i] for i in range(576)])
            self.assertEqual(group.shape,(576,9,2))
            np.testing.assert_allclose(group.mean(axis=(0,1)),list(s["brier"].values()),atol=1e-9)


if __name__ == "__main__":
    unittest.main()

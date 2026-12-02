import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

from model import METHODS, decompose
from study import sweep, validate_config


class DecompositionTests(unittest.TestCase):
    x = np.array([.032, .082, .119])

    def test_analytic_reflections(self):
        f = 1490
        t = 2*np.pi*f*self.x/343
        a = .79-.41j
        for truth in (0, 1, .12+.46j):
            p = a * ((1+truth)*np.cos(t) + 1j*(1-truth)*np.sin(t))
            for method in METHODS:
                r, _ = decompose(f,343,self.x,p,method)
                np.testing.assert_allclose(r,truth,atol=2e-14)

    def test_cramer_formula(self):
        p = np.array([.52+.8j,.61-.44j, .7+.123j])
        for f in (70, 861, 1462, 6831):
            z = np.exp(2j*np.pi*f*self.x/343)
            for method in METHODS[:2]:
                r, info = decompose(f,343,self.x,p,method)
                i,j = (int(n)-1 for n in info["channels"].split("-"))
                ref = (z[i]*p[j]-z[j]*p[i])/(p[i]*z[j].conj()-p[j]*z[i].conj())
                self.assertAlmostEqual(abs(r[0]-ref),0,places=12)

    def test_half_wavelength(self):
        p = np.ones(3)
        self.assertEqual(decompose(3430,343,self.x,p,"fixed")[1]["geometry"],"singular")
        self.assertEqual(decompose(3430,343,self.x,p,"best_pair")[1]["geometry"],"ok")
        for method in METHODS:
            r, info = decompose(3430,343,[.032,.082,.132],p,method)
            self.assertTrue(np.isnan(r[0]))
            self.assertEqual(info["geometry"], "singular")

    def test_pressure_node_is_solvable(self):
        x = [.025,.067,.124]
        f = 343/(4*x[0])
        p = 2*np.cos(2*np.pi*f*np.array(x)/343)
        p[0] = 0
        for method in METHODS:
            r, _ = decompose(f,343,x,p,method)
            np.testing.assert_allclose(r,1,atol=1e-13)

    def test_ratio_undefined_without_incident(self):
        p = np.exp(-2j*np.pi*839*self.x/343)
        for method in METHODS:
            for signal in (p,np.zeros(3)):
                r, info = decompose(839,343,self.x,signal,method)
                self.assertTrue(np.isnan(r[0]))
                self.assertEqual(info["geometry"],"ok")

    def test_equal_common_gain_cancels(self):
        f = 1390
        p = np.exp(2j*np.pi*f*self.x/343) + .5*np.exp(-2j*np.pi*f*self.x/343)
        for method in METHODS:
            a,_ = decompose(f,343,self.x,p,method)
            b,_ = decompose(f,343,self.x,(-3+2j)*p,method)
            np.testing.assert_allclose(a,b,atol=1e-13)

    def test_grid_rejections(self):
        config = json.loads(Path("examples/study.json").read_text())
        config["frequencies_hz"]["last"] = 6999
        with self.assertRaises(ValueError):
            validate_config(config)
        with self.assertRaises(ValueError):
            decompose(300,343,[.1,.1,.23],np.ones(3),"fixed")

    def test_miniature_e2e(self):
        cfg = json.loads(Path("examples/study.json").read_text())
        cfg.update(frequencies_hz={"first":3430,"last":3430,"step":1},replicates=2,
                   layouts_m={"uniform":[.032,.082,.132]},terminations={"rigid":[1,0]})
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            sweep(cfg,path)
            with (path/"coverage.csv").open() as f:
                self.assertTrue(all(r["fraction"]=="0.0" and r["singular_bins"]=="1" for r in csv.DictReader(f)))
            with gzip.open(path/"replicates.csv.gz","rt") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),18)
            self.assertTrue(all(r["R_real"]=="" for r in rows))


if __name__ == "__main__":
    unittest.main()

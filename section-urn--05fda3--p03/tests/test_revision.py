import json
import unittest
from pathlib import Path

import numpy as np

from design_study import chord_cdf
from plan import analyze, compare_cuts, width
from sections import SectionModel, tv


class CertificateTests(unittest.TestCase):
    def test_near_and_unequal_radii(self):
        for radii, edges, p in [
            ([1,1.00000001],[0,.5,1.00000001],[.5,.5]),
            ([1,1.000001],[0,.5,1.000001],[.5,.5]),
            ([1,1e9],[0,1,1e9],[.999999,.000001])
        ]:
            m = SectionModel(radii, edges)
            y = m.predict(p)
            b = m.equivalent_populations(y)[0]
            self.assertEqual(b["min"], b["max"])
            self.assertLess(abs(b["min"]-p[0]), 1e-7)
            for key in ["min_population","max_population"]:
                np.testing.assert_allclose(chord_cdf(radii,edges,b[key]),np.cumsum(y)[:-1],atol=1e-12)

    def test_three_class_near_rank_is_not_structural_redundancy(self):
        radii = [1, 1.0000000000001, 3]
        for cut, p in [(.4, [.2,.4,.4]), (.5, [.35,.25,.4])]:
            edges = [0, cut, .8, 3]
            model = SectionModel(radii, edges)
            y = model.predict(p)
            for reference in (None, p):
                with self.assertRaisesRegex(RuntimeError, "numerically unresolved"):
                    model.equivalent_populations(y, reference)
            with self.assertRaisesRegex(RuntimeError, "numerically unresolved"):
                analyze({"radii": radii, "edges": edges, "target_radius": 1,
                         "probabilities": y.tolist()})

    def test_extreme_report_contains_its_fit(self):
        for radii, edges, data in [
            ([1,1e9],[0,1,1e9],[5e8,1e9]),
            ([1,10000],[.999999999999,1,10000],[10000,10000]),
            ([1,2],[0,.0001,2],[2,2])
        ]:
            report = SectionModel(radii,edges).report(data)
            p = report["methods"]["corrected"]["number_fractions"]
            for i,b in enumerate(report["same_prediction_ranges"]):
                self.assertEqual(b["min"],p[i])
                self.assertEqual(b["max"],p[i])
                self.assertLess(max(abs(chord_cdf(radii,edges,b["min_population"])-chord_cdf(radii,edges,p))),1e-12)

    def test_impossible_or_unsupported_observations(self):
        with self.assertRaises(ValueError):
            SectionModel([1,2],[0,1,2]).equivalent_populations([0.,1.])
        with self.assertRaisesRegex(RuntimeError,"weight ratio"):
            SectionModel([1,2,1e12],[0,1,1e12]).equivalent_populations([.2,.8])
        single = SectionModel([1],[0,.5,1])
        result = single.sampling_range([1000,0],0)
        self.assertEqual((result["status"],result["range"]),("empty",None))

    def test_redundant_split_and_informative_split(self):
        m = SectionModel([1,1.4,2,3],[.8,2,3])
        p = [.35,.25,.25,.15]
        result = compare_cuts(m,0,p,[1,1.4,2.5])
        by_cut = {x["cut"]:x for x in result["candidates_by_gain"]}
        self.assertGreater(by_cut[1]["gain_in_width"], by_cut[1.4]["gain_in_width"])
        self.assertLess(abs(by_cut[2.5]["gain_in_width"]), 1e-8)
        for d in by_cut.values():
            for key in ["min_population","max_population"]:
                np.testing.assert_allclose(chord_cdf(m.radii,d["edges"],d["range"][key]),
                                           np.cumsum(d["bin_fractions"])[:-1],atol=1e-10)

    def test_input_modes_and_sampling_band(self):
        c = json.loads(Path("examples/design/report.json").read_text())
        r = analyze(c)["observation"]
        self.assertEqual(r["status"],"feasible")
        p = r["range"]["max_population"]
        got = chord_cdf(c["radii"], c["edges"], p)
        self.assertLessEqual(abs(got[0]-c["counts"][0]/sum(c["counts"])),r["epsilon"]+1e-9)
        c.pop("counts")
        c["probabilities"] = SectionModel(c["radii"],c["edges"]).predict(c["scenarios"][0]).tolist()
        self.assertTrue(width(analyze(c)["observation"]["range"])>0)
        c["candidates"] = [2.]
        with self.assertRaises(ValueError):
            analyze(c)

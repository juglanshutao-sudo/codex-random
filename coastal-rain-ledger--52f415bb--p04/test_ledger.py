import math
import unittest

class LedgerTests(unittest.TestCase):
    def test_identical_measurements_have_distinct_local_truths(self):
        from v0_witness import witness
        result = witness()
        self.assertEqual(result["uniform"], ["1/4", "1/4"])
        self.assertEqual(result["true_left"], ["1/2", "0"])
        self.assertEqual(result["true_right"], ["0", "1/2"])
        self.assertEqual(result["closure_error"], "0")

    def test_dateline_and_coverage(self):
        from ledger import remap
        case = {"source": {"lon": [179, -179], "lat": [0, 1],
                           "wet_fraction": [[0.5]], "depth_mm": [[10]]},
                "target": {"lon": [-181, -180, -179], "lat": [0, 1]}}
        rows, summary = remap(case)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0]["wet_depth_mm"], 10)
        self.assertAlmostEqual(rows[0]["whole_depth_mm"], 5)
        self.assertAlmostEqual(rows[0]["lower_m3"], 0, delta=1e-6)
        self.assertAlmostEqual(rows[0]["upper_m3"], 2*rows[0]["volume_m3"], delta=1e-5)
        self.assertLess(summary["relative_closure"], 1e-12)

    def test_dry_and_outside_distinct(self):
        from ledger import remap
        rows, _ = remap({"source": {"lon":[0,1], "lat":[0,1], "wet_fraction":[[0]], "depth_mm":[[0]]},
                         "target": {"lon":[0,1,2], "lat":[0,1]}})
        self.assertEqual([row["status"] for row in rows], ["dry", "outside"])
        self.assertTrue(all(r["wet_depth_mm"] is None for r in rows))

    def test_bad_fraction(self):
        from ledger import remap
        with self.assertRaises(ValueError):
            remap({"source":{"lon":[0,1], "lat":[0,1],"wet_fraction":[[1.01]],"depth_mm":[[10]]},
                   "target":{"lon":[0,1],"lat":[0,1]}})

    def test_nearly_dry_identity_and_decimal_global_longitudes(self):
        from ledger import remap, geometry
        for lons in ([154.7,-25.3,154.7], [-11,40.619,331.872,349]):
            _, domain = geometry({"lon":lons,"lat":[-90,90]})
            self.assertAlmostEqual(domain.east-domain.west,360)
        with self.assertRaises(ValueError):
            geometry({"lon":[-11,40.619,331.872,349.000001],"lat":[-90,90]})
        for fraction in (2e-17, 1e-12, 1.-1e-12):
            grid = {"lon":[179,-177],"lat":[-30,30]}
            rows,_ = remap({"source":{**grid,"wet_fraction":[[fraction]],"depth_mm":[[12]]},
                            "target":grid})
            r=rows[0]
            self.assertTrue(math.isclose(r["lower_m3"],r["upper_m3"],rel_tol=1e-14))

    def test_joint_bound_does_not_sum_mutually_incompatible_extrema(self):
        from ledger import region_bounds
        case={"source":{"lon":[0,2],"lat":[0,1],"depth_mm":[[10]],"wet_fraction":[[0.5]]},
              "target":{"lon":[0,1,2],"lat":[0,1]}}
        a=region_bounds(case,[[0,0]])
        both=region_bounds(case,[[0,0],[0,1]])
        self.assertAlmostEqual(a["lower_m3"],0)
        self.assertAlmostEqual(both["upper_m3"],both["lower_m3"])
        self.assertAlmostEqual(both["upper_m3"],a["upper_m3"])
        for selection in ([], [[0,1],[0,1]], [[2,4]], [[True,1]]):
            with self.assertRaises(ValueError):
                region_bounds(case,selection)

    def test_global_area(self):
        from ledger import remap, RADIUS
        rows, _ = remap({"source": {"lon":[0,360], "lat":[-90,90],"wet_fraction":[[1]],"depth_mm":[[1]]},
                         "target":{"lon":[-180,0,180],"lat":[-90,0,90]}})
        self.assertAlmostEqual(sum(r["volume_m3"] for r in rows) / (4*math.pi*RADIUS**2*.001), 1)


class ExperimentTests(unittest.TestCase):
    def test_known_coast_observations_allow_half_cell_error(self):
        from experiment import scenarios, evaluate
        s = scenarios()["half-west"]
        cells, summary, case = evaluate("half-west", s)
        self.assertEqual(len(cells), 2)
        self.assertAlmostEqual(summary["peak_normalized_error"], .5)
        self.assertEqual(summary["bound_misses"], 0)
        self.assertAlmostEqual(cells[0]["truth_m3"]/cells[0]["volume_m3"], 2)

    def test_halfplane_oracles_agree_on_triangle(self):
        from experiment import wet_strip, wet_polygon
        r = (0.,1.,0.,1.)
        self.assertAlmostEqual(wet_strip(r,.5,1),.5)
        self.assertAlmostEqual(wet_polygon(r,.5,1),.5)
        self.assertAlmostEqual(wet_strip((.5,1.,0.,.5),.5,1),0)

    def test_clipped_domain_has_separate_closure_and_geometry_errors(self):
        from experiment import scenarios, evaluate
        rows, summary, case = evaluate("cropped-half",scenarios()["cropped-half"])
        self.assertLess(summary["relative_closure"],1e-12)
        self.assertGreater(summary["truth_total_m3"],summary["source_common_uniform_m3"])

    def test_wrapping_combines_disconnected_pieces_before_bound(self):
        from ledger import remap
        rows, _ = remap({"source":{"lon":[-150,150],"lat":[-30,30],
                                    "wet_fraction":[[.8]],"depth_mm":[[1]]},
                         "target":{"lon":[30,330],"lat":[-30,30]}})
        r = rows[0]
        self.assertAlmostEqual(r["lower_m3"]/r["upper_m3"],.75)

    def test_exact_fraction_and_bound_contracts_survive_roundoff(self):
        from experiment import scenarios, evaluate
        rows,_,_ = evaluate("roundoff",scenarios()["mid-vertical-offset-flat"])
        for row in rows:
            self.assertTrue(0 <= row["wet_fraction"] <= 1)
            self.assertLessEqual(row["lower_m3"],row["upper_m3"])

if __name__ == "__main__":
    unittest.main()

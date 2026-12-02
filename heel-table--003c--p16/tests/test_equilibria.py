import unittest
from types import SimpleNamespace

from equilibria import analyze
from hydrostatics import solve
from section_input import read_case

from test_hydrostatics import ROOT


def inspect(angles, f):
    states = [SimpleNamespace(heel=a, gz=f(a)) for a in angles]
    return analyze(states, f, 1)["events"]


class Equilibria(unittest.TestCase):
    def test_offset_numeric_comparison(self):
        # Independent strip-integration / quadrature results from the external review.
        targets = [(-88.52015162, "unstable", -.0176222),
                   (7.57441300, "stable", .0237212),
                   (87.70031975, "unstable", -.0113388)]
        case = read_case(ROOT / "examples/chine.json")
        def sample(heel):
            return solve(case.points, case.target, case.gravity, heel)
        events = analyze([sample(a) for a in case.angles], lambda a: sample(a).gz, 4.6)["events"]
        self.assertEqual(len(events), 3)
        for e, (a, status, slope) in zip(events, targets):
            self.assertEqual(e["kind"], "crossing")
            self.assertLess(abs(e["heel_deg"] - a), 1e-7)
            self.assertEqual(e["classification"], status)
            self.assertLess(abs(e["local_slope_m_per_deg"] - slope), 1e-7)
            l, r = e["refined_bracket_deg"]
            self.assertLessEqual(r - l, 1e-8)
            self.assertLessEqual(sample(l).gz * sample(r).gz, 0)

    def test_centered_interior_zero_and_boundary(self):
        def righting(a):
            return a * .1
        inside = inspect([-1, 0, 1], righting)
        self.assertEqual(len(inside), 1)
        self.assertEqual(inside[0]["heel_deg"], 0)
        self.assertEqual(inside[0]["classification"], "stable")
        for angles, expected in [([0, 1], "boundary_candidate"), ([0], "single_sample_candidate")]:
            event = inspect(angles, righting)[0]
            self.assertEqual(event["kind"], expected)
            self.assertEqual(event["classification"], "indeterminate")

    def test_tangent_band_and_unresolved_pairs(self):
        tangent = inspect([-1, 0, 1], lambda a: a * a)
        self.assertEqual(tangent[0]["kind"], "tangent_candidate")
        self.assertEqual(tangent[0]["classification"], "indeterminate")
        band = inspect([-1, 0, 1], lambda _: 0.0)
        self.assertEqual(band[0]["kind"], "near_zero_band")
        self.assertEqual(band[0]["sample_interval_deg"], [-1, 1])
        # Same-sign endpoints are insufficient evidence for either hidden root.
        self.assertEqual(inspect([-1, 1], lambda a: a * a - .25), [])

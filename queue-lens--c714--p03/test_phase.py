import unittest

from phase import split_phases
from queue_lens import CONDITIONS, measure, trajectory


class PhaseTests(unittest.TestCase):
    def test_exact_boundary_and_straddling_jobs(self):
        # Even windows [0,2), [4,6). Odd windows [2,4), [6,8).
        # Busy [0,3) and [4,7). Arrival readings 0,1,0.
        report = split_phases([(0, 2.5), (2, .5), (4, 3)], 0, 8, 2)
        even, odd = report["phases"]
        self.assertEqual([even["busy_duration"], odd["busy_duration"]], [4, 2])
        self.assertEqual([even["arrivals"], odd["arrivals"]], [2, 1])
        self.assertAlmostEqual(report["composition_gap"], 1 / 12)
        self.assertAlmostEqual(report["within_phase_gap"], -.5)
        self.assertAlmostEqual(report["paired_gap"], -5 / 12)

    def test_empty_arrival_phase_and_zero_width_phase(self):
        result = split_phases([(0, 3)], 0, 4, 2)
        self.assertIsNone(result["phases"][1]["arrival_busy"])
        self.assertAlmostEqual(result["composition_gap"], .25)
        self.assertAlmostEqual(result["within_phase_gap"], -1.)
        single = split_phases([(0, 3)], .5, 1.5, 2)
        self.assertEqual(single["phases"][1]["duration"], 0)
        self.assertIsNone(single["paired_gap"])

    def test_independent_event_and_work_interval_estimators_agree(self):
        for cond in CONDITIONS:
            jobs = list(trajectory(cond, 140, 341))
            for start, end, block in ((0, 140, 20), (11.25, 111.7, 7.5), (0, 140, 500)):
                report = split_phases(jobs, start, end, block)
                expected = measure(jobs, start, end)["paired_gap"]
                self.assertAlmostEqual(report["paired_gap"], expected)
                self.assertAlmostEqual(report["within_phase_gap"] + report["composition_gap"], expected)


if __name__ == "__main__":
    unittest.main()

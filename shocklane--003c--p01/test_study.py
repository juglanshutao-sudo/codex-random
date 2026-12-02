import unittest

from study import simulate


class ScheduleTests(unittest.TestCase):
    def test_passive_samples_leave_solver_state_unchanged(self):
        args = (100, 0.15, 0.65, "classical_lf")
        base = simulate(*args, "unsplit")
        observed = simulate(*args, "passive")
        self.assertEqual(observed.end, base.end)
        self.assertEqual(len(observed.observations), 20)
        self.assertEqual(observed.steps, base.steps)

    def test_placement_control_matches_update_budget(self):
        args = (100, 0.25, 0.75, "classical_lf")
        near = simulate(*args, "near")
        half = simulate(*args, "half")
        self.assertEqual(near.steps, 40)
        self.assertEqual(near.steps, half.steps)
        self.assertAlmostEqual(near.observations[0][0], 0.00001)
        self.assertAlmostEqual(half.observations[0][0], 0.005)
        self.assertAlmostEqual(near.observations[0][1], 0.50)

    def test_all_schedules_conserve_a_moving_front_including_boundary_flow(self):
        for schedule in ("unsplit", "near", "half", "passive"):
            run = simulate(100, 0.15, 0.65, "classical_lf", schedule)
            self.assertAlmostEqual(run.mass_residual, 0.0, places=13)
            self.assertAlmostEqual(run.boundary_gain, -0.02, places=12)

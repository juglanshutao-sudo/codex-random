import unittest

from phase_sweep import sweep


class PhaseTests(unittest.TestCase):
    def test_eighth_cell_barrier_is_detected_in_eight_of_sixty_four_positions(self):
        rows = sweep(widths=[.125])
        self.assertEqual(sum(r["tagged_cells"] for r in rows), 8)
        for r in rows:
            self.assertAlmostEqual(r["q_ratio_segment"], 1)
            self.assertAlmostEqual(r["q_ratio_midpoint"], r["q_ratio_projection"])
            if r["tagged_cells"] == 0:
                self.assertAlmostEqual(r["q_ratio_midpoint"], 1127/128)
            else:
                self.assertLess(r["q_ratio_midpoint"], .15)

    def test_full_cell_width_preserves_global_flux_at_any_phase(self):
        rows = sweep(widths=[1])
        self.assertTrue(all(r["tagged_cells"] == 1 for r in rows))
        self.assertLess(max(abs(r["q_ratio_midpoint"]-1) for r in rows), 1e-10)
        self.assertGreater(max(r["center_error_midpoint"] for r in rows), .1)

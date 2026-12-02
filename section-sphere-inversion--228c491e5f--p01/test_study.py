import unittest


class StudyDesign(unittest.TestCase):
    def test_seeds_and_primary_group_selection(self):
        from study import groups
        design = list(groups())
        self.assertEqual(len(design), 16)
        self.assertEqual(design[9], (9, 2, .25, 800))
        self.assertEqual(design[-1], (15, 3, .5, 800))

    def test_loss_of_small_profiles_changes_population_tail(self):
        from study import observed_q
        ideal = observed_q(1, 2, .25, 0)
        self.assertAlmostEqual(ideal, .4 * (3/4)**.5)
        self.assertGreater(observed_q(1, 2, .25, .75), ideal)

    def test_paired_ratio_mcse_preserves_covariance(self):
        from study import ratio_se
        self.assertEqual(ratio_se([1, 4, 9], [4, 16, 36]), (.5, 0))

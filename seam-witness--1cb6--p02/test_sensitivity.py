import unittest
from sensitivity import stroke_image
from seam import carve, fixture, metrics


class StrokeControlChecks(unittest.TestCase):
    def test_original_witness_is_first_flat_translation(self):
        self.assertEqual(fixture("stroke", 0), stroke_image(1, False))

    def test_strict_optimum_geometry(self):
        for column in range(1, 31):
            image, mask = stroke_image(column, True)
            for row in image:
                zero_join_columns = [x for x in range(1, 31) if row[x - 1] == row[x + 1]]
                self.assertEqual(zero_join_columns, [column])
            forward = carve(image, "forward", 1)
            self.assertEqual(forward.costs, [0])
            self.assertEqual(forward.seams, [[column] * 24])
            self.assertEqual(metrics(forward, mask)["feature_kept"], 0)
            self.assertEqual(metrics(carve(image, "backward", 1), mask)["feature_kept"], 24)

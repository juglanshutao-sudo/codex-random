"""Coordinates encoded in RGB independently reveal a wrong row, column or time."""
import unittest
import numpy as np
try:
    import slits
except ModuleNotFoundError:
    slits = None


class Cube(unittest.TestCase):
    def test_reversed_time_and_oblique_slit(self):
        self.assertIsNotNone(slits, "slit sampler is not implemented")
        score = {"width": 3, "knots": [[0, 1, 0, 1], [1, 0, 1, 0]]}
        frames = []
        for time in range(3):
            rows, cols = np.indices((3, 5))
            frames.append(np.stack((time + rows*0, cols, rows), axis=2).astype('uint8'))
        strips = slits.plan(score, 5, 3)
        picture = slits.expose(iter(frames), strips, 5, 3, 3)
        self.assertEqual(picture.tolist(), [
            [[2,0,0],[1,2,0],[0,4,0]],
            [[2,2,1],[1,2,1],[0,2,1]],
            [[2,4,2],[1,2,2],[0,0,2]],
        ])

    def test_decimal_score_half_tie(self):
        score = {"width":13, "knots":[[0,0,0,0],[0.9,1,0.1,0.5],[1,1,0.8,0.9]]}
        # At phase 11/12 the top slit is precisely 6.5 source pixels.
        self.assertEqual(slits.plan(score,31,31)[11,1],7)

    def test_single_frame_single_row(self):
        score = {"width":3, "knots":[[0,1,0,1],[1,0,1,0]]}
        frame = np.array([[[30,0,0],[40,0,0],[50,0,0]]],dtype=np.uint8)
        answer = slits.expose([frame],slits.plan(score,3,1),3,1,1)
        self.assertEqual(answer[0,:,0].tolist(), [30,40,50])

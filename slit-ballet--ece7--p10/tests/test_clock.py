import unittest
from slits import plan

class FrameClock(unittest.TestCase):
    def test_variable_exposure_reverse_and_hold(self):
        score = {"width": 11, "knots": [[0,0,0,0],[1,1,1,1]]}
        forward = plan(score, 2, 3, [100,800,100])[:,0].tolist()
        self.assertEqual(forward, [0]+[1]*8+[2,2])
        score["knots"] = [[0,1,0,0],[1,0,1,1]]
        self.assertEqual(plan(score,2,3,[100,800,100])[:,0].tolist(), forward[::-1])
        score["knots"] = [[0,.4,0,0],[1,.4,1,1]]
        self.assertEqual(plan(score,2,3,[100,800,100])[:,0].tolist(), [1]*11)

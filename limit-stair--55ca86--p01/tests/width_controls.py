from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from subgroup import low_limit_arm
from width_study import measurement, summarize


class WidthControls(unittest.TestCase):
    def test_no_arm_is_a_refusal(self):
        group=low_limit_arm([3],[True],[2],.5,.1,0)
        row=measurement(group['interval'],1)
        self.assertEqual(group['status'],'no_matching_samples')
        self.assertEqual(row['issued'],0)
        self.assertEqual(row['cover'],0)

    def test_one_member_is_whole_support(self):
        group=low_limit_arm([.45,2],[True,False],[.25,2],.25,.1,0)
        row=measurement(group['interval'],.4)
        self.assertEqual(group['status'],'whole_support')
        self.assertEqual((row['issued'],row['informative'],row['cover']),(1,0,1))
        stats=summarize([row,measurement(None,.4)])
        self.assertEqual(stats['joint_issue_cover'],.5)
        self.assertEqual(stats['informative_issue_cover'],0)
        self.assertEqual(stats['cover_given_issued'],1)

    def test_strict_upper_boundary_excluded(self):
        group=low_limit_arm([2]*100,[False]*100,[2]*100,2,.1,0)
        interval=group['interval']
        self.assertEqual(measurement(interval,2)['cover'],0)
        self.assertEqual(measurement(interval,np.nextafter(2.,0.))['cover'],1)

if __name__=='__main__':
    unittest.main(verbosity=2)

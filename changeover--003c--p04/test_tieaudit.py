import unittest

from schedule import Job
from tieaudit import audit


class TieAuditTest(unittest.TestCase):
    def test_bounded_tied_paths_do_not_certify_global_extrema(self):
        jobs = [Job("A",0,1,3,0), Job("B",0,1,3,1), Job("C",1,2,5,1)]
        setup = [[0,1],[1,0]]
        first = audit(jobs, setup, 1)
        self.assertEqual((first['optimal_proposals'],first['evaluated'],first['exhaustive']), (2,1,False))
        both = audit(jobs,setup,2)
        self.assertEqual(both['observed_min']['value'],5)
        self.assertEqual(both['observed_max'],{'value':8,'proposal':['B','C'],'repaired':['B','C']})
        self.assertTrue(both['exhaustive'])

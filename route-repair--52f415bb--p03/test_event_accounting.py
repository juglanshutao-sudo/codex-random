import unittest
from study import replay


class ChangeAccounting(unittest.TestCase):
    def test_idempotent_updates(self):
        trace = dict(width=2, height=1, start=0, goal=1, edges=[[0,1,3]],
                     events=[dict(name=str(w), set=[[1,0,w]]) for w in (3,None,None,3)])
        steps = [row for row, _ in replay(trace)]
        self.assertEqual([r['requested_edits'] for r in steps], [0,1,1,1,1])
        self.assertEqual([r['edits'] for r in steps], [0,0,1,0,1])
        self.assertEqual([r['touched_prior_path'] for r in steps], [0,0,1,0,0])

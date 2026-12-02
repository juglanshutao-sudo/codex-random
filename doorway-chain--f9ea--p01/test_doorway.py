import itertools
import unittest
from doorway import GRAPHS, METHODS, oracle, simulate, transition


class DoorwayTests(unittest.TestCase):
    def test_independent_one_step_fixture(self):
        for method,truth in [('local',1/936),('mixed',83/1872)]:
            e = oracle('doorway',12,1,method,(1,))[1]
            for metric in ('expected_occupancy','expected_crossings'):
                self.assertAlmostEqual(e[metric],truth,15)

    def test_balance_stochasticity(self):
        for graph,m,r,method in itertools.product(GRAPHS,(6,12,24),(1,4),METHODS):
            matrix,pi = transition(graph,m,r,method)
            for x,row in enumerate(matrix):
                self.assertAlmostEqual(sum(row),1)
                self.assertGreaterEqual(min(row),-1e-15)
                for y,p in enumerate(row):
                    self.assertAlmostEqual(pi[x]*p,pi[y]*matrix[y][x],15)

    def test_trajectory_budget_and_replay(self):
        starts = []
        for method in METHODS:
            trace = []
            key = ('doorway',12,4,method,9)
            events = simulate(*key,(64,256),trace.append)
            starts.append(trace[0]['before'])
            self.assertEqual(simulate(*key,(64,))[64],events[64])
            for t,row in events.items():
                chunk=trace[:t]
                self.assertEqual(row['attempts'],len(chunk))
                self.assertEqual(row['target_reads'],t)
                self.assertEqual(row['right_visits'],sum(e['after']>=12 for e in chunk))
                self.assertEqual(row['crossings'],sum((e['before']>=12)!=(e['after']>=12) for e in chunk))
                self.assertEqual(row['accepted'],sum(e['accepted'] for e in chunk))
                for event in chunk:
                    if not event['accepted']:
                        self.assertEqual(event['before'],event['after'])
                    if event['branch']=='local' and event['before']//12 != event['proposal']//12:
                        self.assertEqual({event['before'],event['proposal']},{0,12})
        self.assertEqual(starts[0],starts[1])

import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from diagnostics import GROUPS,paired_effects,support_grid
from slope import Learner,move

class TransferTests(unittest.TestCase):
    def test_parameters_separate_on_free_transition(self):
        s=(-.42,.019)
        base=move(s,1,'standard')[1]
        steep=move(s,1,'steep')[1]
        drag=move(s,1,'drag')[1]
        joint=move(s,1,'headwind')[1]
        self.assertAlmostEqual(drag-base,-.009*.019)
        self.assertAlmostEqual(joint-steep,drag-base)
        self.assertNotEqual(steep,base)

    def test_support_is_not_inferred_from_action(self):
        model=Learner(layers=1)
        s=(-.5,0)
        self.assertEqual(model.explain(s)['kind'],'zero')
        self.assertEqual(model.explain(s)['recorded'],0)
        t,=model.tiles(s)
        model.weights[t]=[0.,0.,0.]
        self.assertEqual(model.explain(s)['kind'],'zero')
        self.assertEqual(model.explain(s)['recorded'],1)
        model.weights[t]=[-2.,-1.,-1.]
        self.assertEqual((model.explain(s)['kind'],model.explain(s)['action']),('tie',1))
        model.weights[t]=[-2.,-1.,-3.]
        self.assertEqual(model.explain(s)['kind'],'coast')

    def test_seed11_flat_grid(self):
        m=Learner.load(ROOT/'examples/SARSA.11.json')
        grid,counts=support_grid(m)
        self.assertEqual(sum(counts.values()),120*72)
        self.assertEqual(counts['zero'],663)
        self.assertEqual(len(grid),72)

    def test_paired_reversals_and_missing_group(self):
        rows=[]
        for i,outcomes in enumerate([[True,True,True,False],[False,True,False,True]]):
            for c,outcome in zip(GROUPS,outcomes):
                rows.append(dict(seed=11,policy='SARSA',trial=i,start=i,goal=outcome,condition=c))
        effects=paired_effects(rows)
        joint=effects[-1]
        self.assertEqual((joint['goals'],joint['lost_from_standard'],joint['gained_from_standard']),(1,1,1))
        self.assertEqual(joint['interaction_pp'],-50)
        with self.assertRaises(ValueError):
            paired_effects(rows[:-1])

    def test_review_metric_order_reversal(self):
        with (ROOT/'examples/summary.csv').open() as f:
            r={v['policy']:v for v in csv.DictReader(f) if v['seed']=='47' and v['condition']=='headwind'}
        self.assertEqual((int(r['SARSA']['goals']),int(r['momentum']['goals'])),(15,22))
        self.assertLess(float(r['SARSA']['mean_capped']),float(r['momentum']['mean_capped']))

if __name__=='__main__':
    unittest.main()

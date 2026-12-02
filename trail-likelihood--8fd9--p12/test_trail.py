import copy
import itertools
import math
import tempfile
import unittest
from pathlib import Path

from trail import Network, correct, decode, digest, evaluate, fit, match, read, write
from fixtures import demo_data


class TrailTests(unittest.TestCase):
    def setUp(self):
        self.data = demo_data()
        self.net = Network(self.data['network'])
        self.model = fit(self.data)

    def test_group_holdout_and_baseline(self):
        report = evaluate(self.data, self.model)
        self.assertTrue(set(self.model['train_ids']).isdisjoint(row['trace'] for row in report['traces']))
        self.assertGreater(report['viterbi_accuracy'], report['nearest_accuracy'] + .05)
        self.assertGreater(len(report['traces']), 9)

    def test_retraining_changes_both_parameters_and_model_reopens(self):
        changed = correct(self.data, 'train-000', 2, 'lower0', 'checked against generator')
        self.assertNotEqual(changed['traces'][0]['points'][2]['label'], self.data['traces'][0]['points'][2]['label'])
        model = fit(changed)
        self.assertNotEqual(model['sigma_m'], self.model['sigma_m'])
        self.assertNotEqual(model['beta_m'], self.model['beta_m'])
        self.assertEqual(changed['edits'][-1]['old'], 'upper0')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'model.json'
            write(path, model)
            self.assertEqual(read(path), model)
            with self.assertRaises(FileExistsError):
                write(path, self.model)

    def test_unlabeled_inference_and_exact_margins(self):
        net = Network({'nodes':{'a':[0,0],'b':[12,0],'c':[0,8],'d':[12,8]},
                       'edges':{'low':['a','b'],'high':['c','d'],'join':['a','c']}})
        points = [{'x':6,'y':1}, {'x':8,'y':5}, {'x':9,'y':1}]
        params = {'sigma_m':3., 'beta_m':2., 'network_hash':net.fingerprint}
        report = decode(net, points, params)
        rows = [net.project_all(p) for p in points]
        def cost(path):
            emission = sum(rows[i][e].error**2 / 18 for i,e in enumerate(path))
            transition = sum(abs(net.route_distance(rows[i-1][path[i-1]], rows[i][path[i]]) -
                                 math.dist([points[i-1]['x'],points[i-1]['y']], [points[i]['x'],points[i]['y']])) / 2
                             for i in range(1,len(path)))
            return emission + transition
        all_paths = sorted((cost(path), path) for path in itertools.product(net.edges, repeat=len(points)))
        self.assertEqual(tuple(r['edge'] for r in report), all_paths[0][1])
        for i,r in enumerate(report):
            other = min(c for c,p in all_paths if p[i] != r['edge'])
            self.assertAlmostEqual(r['margin_nats'], other - all_paths[0][0], places=6)

    def test_holdout_cannot_be_corrected_or_used_as_training(self):
        with self.assertRaises(ValueError):
            correct(self.data, 'test-000', 0, 'lower0', 'oops')
        self.data['traces'][-1]['points'][0]['label']='lower0'
        self.assertEqual(self.model, fit(self.data))
        with self.assertRaises(ValueError):
            evaluate(self.data, dict(self.model,train_ids=['test-000']))

    def test_copied_observations_cannot_be_hidden_by_renaming_or_relabeling(self):
        copied = copy.deepcopy(next(t for t in self.data["traces"] if t["split"] == "train"))
        copied.update(id="renamed-heldout", split="test")
        copied["points"][0]["label"] = "lower0"
        self.data["traces"].append(copied)
        with self.assertRaisesRegex(ValueError, "observations"):
            evaluate(self.data, self.model)
        legacy = {key: value for key, value in self.model.items() if key != "training_observation_hashes"}
        legacy["format"] = 1
        with self.assertRaisesRegex(ValueError, "observations"):
            evaluate(self.data, legacy)

    def test_training_review_flags_disputed_label_without_showing_test_answers(self):
        review=match(self.data,self.model,'train-000')
        self.assertIn(2,review['review_indices'])
        self.assertEqual(review['points'][2]['training_label'],'upper0')
        hidden=match(self.data,self.model,'test-000')
        self.assertNotIn('training_label',hidden['points'][0])

    def test_hashes_and_invalid_observations(self):
        with self.assertRaises(ValueError):
            decode(self.net, [{'x':1,'y':2}], dict(self.model,network_hash='bad'))
        with self.assertRaises(ValueError):
            decode(self.net, [{'x':float('nan'),'y':2}], self.model)
        self.assertEqual(digest({'a':1,'b':2}),digest({'b':2,'a':1}))

if __name__ == '__main__':
    unittest.main()

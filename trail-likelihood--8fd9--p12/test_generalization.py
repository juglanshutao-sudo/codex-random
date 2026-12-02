import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fixtures import demo_data
from trail import Network, evaluate, fit, read, trace_result


class EvidenceTests(unittest.TestCase):
    def test_model_schema_and_legacy_holdout(self):
        data = demo_data()
        current = fit(data)
        self.assertEqual(current['format'], 2)
        self.assertEqual(evaluate(data, current)['holdout_check'], 'ids-and-observations')
        legacy = dict(current, format=1)
        del legacy['training_observation_hashes']
        self.assertEqual(evaluate(data, legacy)['holdout_check'], 'ids-and-observations')
        data['traces'][0]['source'] = 'different training revision'
        with self.assertRaisesRegex(ValueError, 'revision'):
            evaluate(data, legacy)

    def test_broken_model_and_duplicates_in_test_refused(self):
        data = demo_data()
        model = fit(data)
        with self.assertRaisesRegex(ValueError, 'format'):
            evaluate(data, dict(model, format=42))
        broken = dict(model, training_observation_hashes=[])
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            evaluate(data, broken)
        duplicate = copy.deepcopy(data['traces'][-1])
        duplicate['id'] = 'second-copy-in-test'
        data['traces'].append(duplicate)
        with self.assertRaisesRegex(ValueError, 'duplicate evaluation observations'):
            evaluate(data, model)

    def test_unseen_routes_paired_noise_and_review_coverage(self):
        import generalization as study
        base = demo_data()
        network = base['network']
        train = [t for t in base['traces'] if t['split']=='train']
        routes = study.training_routes(train,base['source']['annotation_exercise'])
        new = study.route_edges(network, study.HELD_OUT_ROUTES[0])
        self.assertFalse(study.covered(new, routes))
        self.assertTrue(study.covered(tuple(reversed(new[1:4])), [new]))
        a = study.simulate(network, study.HELD_OUT_ROUTES[0],13,2,0)
        b = study.simulate(network, study.HELD_OUT_ROUTES[0],13,10,.85)
        self.assertEqual([p['label'] for p in a],[p['label'] for p in b])
        self.assertNotEqual(a,b)
        row=trace_result({'id':'one','points':a},fit(base),Network(network))
        self.assertEqual(row['model_errors'],len(row['errors']))
        self.assertEqual(row['errors_reviewed'],sum(e['queued'] for e in row['errors']))
        self.assertLessEqual(row['errors_reviewed'],row['queued'])

    def test_end_to_end_holdout_partitions_and_error_counts(self):
        import generalization as study
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            study.run(root)
            synthetic = read(root/'synthetic-summary.json')
            original = [tuple(s) for s in synthetic['train_route_edge_sequences']]
            held_out = [tuple(s) for s in synthetic['held_out_edge_sequences']]
            self.assertEqual(len({min(s,s[::-1]) for s in held_out}),6)
            self.assertTrue(all(not study.covered(s,original) for s in held_out))
            all_walks = []
            for regime in synthetic['regimes']:
                rows = read(root/(regime['name']+'-traces.json'))['traces']
                all_walks.append([(r['route'],r['seed'],r['n']) for r in rows])
                found=sum(e['queued'] for r in rows for e in r['errors'])
                self.assertEqual(regime['errors_reviewed'],found)
                self.assertEqual(regime['model_errors'],sum(len(r['errors']) for r in rows))
                self.assertEqual(regime['traces'],len(held_out)*study.REPEATS)
            self.assertTrue(all(w==all_walks[0] for w in all_walks))
            public=read(root/'public-transfer.json')
            self.assertEqual(set(public['test_drives']),{'public-drive-03','public-drive-04'})
            self.assertEqual(public['local_result']['points'],public['transfer_result']['points'])
            self.assertEqual(public['transfer_parameters']['source_model_hash'],synthetic['model_hash'])

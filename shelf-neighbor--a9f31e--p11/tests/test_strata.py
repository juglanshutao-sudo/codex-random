from pathlib import Path
import tempfile
import unittest

from shelf import main
from strata import support_band

DEMO=Path(__file__).resolve().parents[1]/'examples/loans.csv'


class StrataTests(unittest.TestCase):
    def test_partitions_and_ranks_consistent_with_full_denominator(self):
        with tempfile.TemporaryDirectory() as path:
            events=Path(path)/'events.csv'
            model=Path(path)/'model.json'
            events.write_text(DEMO.read_text() + 'e19,2024-02-01,Aster,Winter knots\n')
            main(['fit',str(events),str(model),'--cutoff','2024-01-01'])
            args=['evaluate',str(model),str(events),'-k','1']
            report=main([*args,'--strata'])
            strata=report.pop('strata')
            self.assertEqual(main(args),report)
            reach=strata['reach']
            self.assertEqual({k:v['events'] for k,v in reach.items()}, {
                'outside_training_catalog':1,'already_borrowed':1,'cold_catalog_candidate':2,
                'warm_with_edge':1,'warm_without_edge':1})
            self.assertEqual(reach['warm_with_edge']['neighbor']['hits'],1)
            for groups in strata.values():
                for method in ['neighbor','popularity']:
                    self.assertEqual(sum(r['events'] for r in groups.values()),6)
                    self.assertEqual(sum(r[method]['hits'] for r in groups.values()),
                                     report['methods'][method]['all']['hits'])
                    rr=sum(r['events']*(r[method]['mrr_at_k'] or 0) for r in groups.values())
                    self.assertAlmostEqual(rr/6,report['methods'][method]['all']['mrr_at_k'])
            self.assertIsNone(strata['target_training_readers']['20+']['neighbor']['hit_at_k'])

    def test_support_band_boundaries(self):
        self.assertEqual([support_band(n) for n in [0,1,2,4,5,19,20,100]],
                         ['absent','1','2-4','2-4','5-19','5-19','20+','20+'])

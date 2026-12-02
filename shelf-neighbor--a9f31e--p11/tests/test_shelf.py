import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from formats import convert_zenodo, iso_day, load_events
from model import Shelf, train
from shelf import main

BASE = Path(__file__).resolve().parents[1]
DEMO = BASE/'examples/loans.csv'
CUT = iso_day('2024-01-01')


class ShelfTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.events, self.digest = load_events(DEMO)
        self.model = self.work/'model'
        self.runfit(self.model)

    def runfit(self, out, *extra):
        return main(['fit', str(DEMO), str(out), '--cutoff', str(CUT), *map(str,extra)])

    def test_hand_count_and_contribution_ledger(self):
        top = main(['recommend',str(self.model),'Aster'])[0]
        self.assertEqual(top['item'], 'Lantern coast')
        # Two common Reed readers / sqrt(4*3) * 2/7. One Salt / sqrt(2*3) * 1/6.
        units = [p['units'] for p in top['contributions']]
        self.assertEqual(units, [750,164957,68041])
        self.assertEqual(top['score_units'], sum(units))
        edges = main(['related',str(self.model),'Reed atlas'])
        self.assertEqual(edges[0]['score_units'],164957)
        self.assertEqual(edges[0]['contributions'][0]['overlap'],2)

    def test_history_is_binary_and_fit_independent_of_future(self):
        a = train(self.events,CUT,set(),self.digest)
        prior = [e for e in self.events if e.day < CUT and e.event_id != 'e03']
        b = train(prior,CUT,set(),self.digest)
        self.assertEqual(a['histories'],b['histories'])
        self.assertEqual(a['pairs'],b['pairs'])
        self.assertNotIn('New volume', Shelf(a).pop)
        self.assertEqual(a['training_events'],13)

    def test_holdout_counts_and_cold_fallback(self):
        report = main(['evaluate', str(self.model), str(DEMO), '-k', '1'])
        gs = report['groups']
        self.assertEqual(gs['all'],dict(events=5,readers=2,eligible=3,repeat_training_item=1,unseen_catalog=1))
        self.assertEqual(report['methods']['neighbor']['warm'],dict(hits=1,hit_at_k=1/3,mrr_at_k=1/3))
        self.assertEqual(report['methods']['neighbor']['cold'],report['methods']['popularity']['cold'])
        cold = main(['recommend',str(self.model),'unknown'])
        self.assertTrue(all(len(x['contributions'])==1 for x in cold))
        self.assertEqual(main(['related',str(self.model),'missing']),[])

    def test_mark_and_restore(self):
        mark, restored = self.work/'mark', self.work/'restored'
        main(['mark',str(DEMO),str(mark),'e05'])
        corrected = self.work/'corrected'
        self.runfit(corrected,'--ledger',mark)
        before = main(['recommend',str(self.model),'Aster'])
        after = main(['recommend',str(corrected),'Aster'])
        self.assertLess(after[0]['score_units'], before[0]['score_units'])
        self.assertEqual(after[0]['contributions'][1]['overlap'],1)
        main(['mark',str(DEMO),str(restored),'e05','--previous',str(mark),'--restore'])
        reopened = self.work/'reopened'
        self.runfit(reopened,'--ledger',restored)
        self.assertEqual(self.model.read_bytes(),reopened.read_bytes())

    def test_reject_holdout_correction_missing_id_and_wrong_source(self):
        mark = self.work/'mark'
        with self.assertRaisesRegex(ValueError,'unknown event'):
            main(['mark',str(DEMO),str(mark),'e00'])
        main(['mark',str(DEMO),str(mark),'e14'])
        with self.assertRaisesRegex(ValueError,'held-out'):
            self.runfit(self.work/'rejected','--ledger',mark)
        different = self.work/'different'
        different.write_text(DEMO.read_text().replace('Aster','Astra'))
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):
            main(['fit',str(different),str(self.work/'new'),'--cutoff',str(CUT),'--ledger',str(mark)])
        with self.assertRaisesRegex(ValueError,'differs'):
            main(['evaluate',str(self.model),str(different)])
        self.assertFalse((self.work/'rejected').exists())

    def test_immutable_outputs_invalid_csv_no_partial_writes(self):
        original = self.model.read_bytes()
        with self.assertRaises(FileExistsError):
            self.runfit(self.model)
        self.assertEqual(original,self.model.read_bytes())
        bad = self.work/'bad'
        for extra in ['e01,2023-12-22,X,A','unique,2023-02-30,X,A','unique,2023-12-01,X,']:
            bad.write_text(DEMO.read_text()+extra+'\n')
            with self.assertRaises(ValueError):
                load_events(bad)
        with self.assertRaisesRegex(ValueError,'MD5'):
            convert_zenodo(DEMO,self.work/'converted')
        self.assertFalse((self.work/'converted').exists())

    def test_empty_splits_and_exhausted_catalog(self):
        with self.assertRaisesRegex(ValueError,'empty training'):
            train(self.events,iso_day('2000-01-01'),set(),self.digest)
        out = self.work/'all'
        main(['fit',str(DEMO),str(out),'--cutoff','2025-01-01'])
        with self.assertRaisesRegex(ValueError,'empty holdout'):
            main(['evaluate',str(out),str(DEMO)])
        single = Shelf(train(self.events[:1],CUT,set(),self.digest))
        self.assertEqual(single.rank('Aster',10),[])

    def test_cli_returns_valid_json_and_clean_error(self):
        proc = subprocess.run([sys.executable,str(BASE/'shelf.py'),'recommend',str(self.model),'Aster','-k','1'],
                              capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout)[0]['item'],'Lantern coast')
        proc = subprocess.run([sys.executable,str(BASE/'shelf.py'),'fit',str(DEMO),str(self.model),'--cutoff',str(CUT)],
                              capture_output=True,text=True)
        self.assertNotEqual(proc.returncode,0)
        self.assertNotIn('Traceback',proc.stderr)

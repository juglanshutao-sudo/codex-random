import contextlib
import io
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ledger import PlanError, load_plan, replay, validate
from paperwork import compare, render_packet, sheets
from wing_preset import main


def book(n):
    return json.loads((ROOT/'examples'/f'dress-{n}.json').read_text())


class Rehearsal(unittest.TestCase):
    def test_paper_change_notice_names_and_hold(self):
        from paperwork import render_diff
        first, broken, fixed = [validate(book(i)) for i in (1, 2, 3)]
        def notice(a, b):
            return render_diff(a, b, compare(a, b))
        self.assertIn("<strong>HOLD", notice(first, broken))
        self.assertNotIn("<strong>HOLD", notice(broken, fixed))
        raw = book(1)
        raw["props"][0]["name"] = "Ribbon Key"
        renamed = validate(raw)
        section = notice(first, renamed).split("wing/left</header>")[1].split("</section>")[0]
        self.assertIn("Ribbon Key", section)
        self.assertIn(first["props"]["K1"]["name"], section)

    def test_baseline_and_misplaced_copy(self):
        first = replay(validate(book(1)))
        changed = replay(validate(book(2)))
        self.assertEqual(['Ana','Bo'],[s['position'] for s in first['final'].values()])
        bad=changed['trace']['again-1']
        self.assertEqual(('mismatch','SL','drop-1'),(bad['status'],bad['before']['position'],bad['before']['last']))
        self.assertEqual(first['final']['K2'],changed['final']['K2'])

    def test_handoff_one_changed_role_without_unrelated_calls(self):
        from paperwork import select_notice
        a, b = validate(book(1)), validate(book(2))
        diff = select_notice(compare(a, b), ["wing/right"])
        self.assertEqual(list(diff["pages"]), ["wing/right"])
        self.assertEqual(diff["holds"], ["K1"])
        self.assertNotIn("get-2", [e["move"] for e in diff["events"]])
        with self.assertRaises(PlanError):
            select_notice(compare(a, b), ["no-such-sheet"])

    def test_same_beat_requires_order(self):
        raw=book(1)
        raw['moves'][1]['cue']='Q1'
        trace=replay(validate(raw))
        self.assertEqual('collision',trace['trace']['get-1']['status'])
        self.assertEqual('collision',trace['trace']['drop-1']['status'])
        raw['moves'].reverse()
        self.assertEqual(trace,replay(validate(raw)))
        raw['moves'][-2]['step']=2
        self.assertEqual('ok',replay(validate(raw))['trace']['drop-1']['status'])

    def test_conditional_remains_unverified(self):
        raw=book(2)
        raw['moves'].append(dict(id='pickup',cue='Q4',step=2,prop='K1',operator='Kit',**{'from':'SL','to':'Kit'}))
        plan=validate(raw)
        run=replay(plan)
        self.assertEqual('conditional',run['trace']['pickup']['status'])
        reset=sheets(plan,run)['reset']['rows']['reset/K1']
        self.assertEqual('hold',reset['status'])
        self.assertIn('Kit',reset['action'])
        self.assertIn('Q2',reset['note'])

    def test_revision_ripple_and_repair(self):
        a,b,c=[validate(book(i)) for i in (1,2,3)]
        diff=compare(a,b)
        summary={m['move']:(m['direct'],m['impact']) for m in diff['events']}
        self.assertEqual(('edited','different custody'),summary['drop-1'])
        self.assertEqual(('same','new conflict'),summary['again-1'])
        self.assertEqual(('same','still valid'),summary['get-2'])
        self.assertNotIn('copy/K2',diff['pages'])
        self.assertIn('wing/right',diff['pages'])
        corrected={e['move']:e for e in compare(b,c)['events']}
        self.assertEqual('restored',corrected['again-1']['impact'])
        self.assertEqual('Ana',replay(c)['final']['K1']['position'])

    def test_removed_cue_and_preset(self):
        a=book(1)
        b=deepcopy(a)
        b['moves'].pop(0)
        b['cues'].pop(0)
        b['props'][0]['preset']='Ana'
        d=compare(validate(a),validate(b))
        self.assertEqual('removed',[e for e in d['events'] if e['move']=='get-1'][0]['direct'])
        self.assertIn('preset/K1',[r['key'] for r in d['pages']['wing/left']['changes']])

    def test_same_title_distinct_ids_and_unmoved_copy(self):
        raw=book(1)
        raw['moves']=[]
        plan=validate(raw)
        pages=sheets(plan,replay(plan))
        self.assertIn('Verify at',pages['reset']['rows']['reset/K1']['action'])
        self.assertNotIn('reset/K2',pages['copy/K1']['rows'])

    def test_input_failures(self):
        for section, field, value in [('moves','cue','missing'),('props','reset_by','SR'),('cues','order',True),
                                      ('moves','step',0),('places','kind','room'),('moves','from','Ana')]:
            raw=book(1)
            raw[section][0][field]=value
            with self.subTest(field=field),self.assertRaises(PlanError):
                validate(raw)
        with self.assertRaises(PlanError):
            a,b=validate(book(1)),validate(book(2))
            b['production']='another-show'
            compare(a,b)

    def test_html_escaping_and_duplicate_fields(self):
        raw=book(1)
        raw['title']='<glass & brass>'
        p=validate(raw)
        self.assertIn('&lt;glass &amp; brass&gt;',render_packet(p,sheets(p,replay(p))))
        with TemporaryDirectory() as tmp:
            invalid=Path(tmp)/'bad.json'
            invalid.write_text('{"id":"a","id":"b"}')
            with self.assertRaises(PlanError):
                load_plan(invalid)

    def test_cli(self):
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            out=Path(tmp)/'packet.json'
            src=ROOT/'examples'/'dress-2.json'
            self.assertEqual(2,main(['audit',str(src)]))
            self.assertEqual(0,main(['packet',str(src),'--sheet','wing/right','--format','json','-o',str(out)]))
            self.assertEqual(['wing/right'],list(json.loads(out.read_text())['pages']))
            self.assertEqual(1,main(['packet',str(src),'-o',str(src)]))
            previous=out.read_bytes()
            self.assertEqual(1,main(['packet',str(src),'--sheet','missing','-o',str(out)]))
            self.assertEqual(previous,out.read_bytes())

if __name__=='__main__':
    unittest.main()

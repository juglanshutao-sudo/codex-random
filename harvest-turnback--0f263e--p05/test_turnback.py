from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

from turnback import audit, InputError, OAI

HERE = Path(__file__).resolve().parent
CLOCK = '2026-09-09T10:13:00Z'


class Replay(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        shutil.copytree(HERE / 'demo/interruption', self.folder, dirs_exist_ok=True)
        self.full = json.loads((self.folder / 'completed.json').read_text())
        self.incomplete = json.loads((self.folder / 'incomplete.json').read_text())

    def run_input(self, data, clock=CLOCK, end=None):
        path = self.folder / 'audit-input.json'
        path.write_text(json.dumps(data))
        return audit(path, clock, end)

    def change_xml(self, filename, mutate):
        path = self.folder / filename
        tree = ET.parse(path)
        mutate(tree.getroot())
        tree.write(path, encoding='utf-8')

    def test_closed_windows_and_provenance(self):
        r = self.run_input(self.full, end='2026-09-06')
        self.assertEqual(r, json.loads((self.folder / 'receipt.json').read_text()))
        self.assertEqual([w['accepted_attempt'] for w in r['windows']], [2,1])
        self.assertEqual(r['checkpoint']['until'], '2026-09-04')
        self.assertEqual(len(r['changes']), 4)
        self.assertEqual(len(r['conflicts']), 1)
        self.assertEqual(r['conflicts'][0]['identifier'], 'oai:municipal:canal')
        self.assertEqual([len(v['seen']) for v in r['changes'] if len(v['seen'])>1],[3])
        self.assertEqual([v['identifier'] for v in r['changes'] if v['action']=='delete'],['oai:municipal:bank'])
        self.assertEqual(parse_qs(urlsplit(r['next_request']).query)['from'],['2026-09-04'])

    def test_duplicates_do_not_advance_or_book_twice(self):
        r = self.run_input(self.incomplete)
        self.assertEqual(r['checkpoint']['until'], '2026-09-01')
        self.assertEqual(len(r['changes'][0]['seen']), 1)
        self.assertFalse(r['changes'][0]['in_completed_attempt'])
        self.assertEqual(r['windows'][0]['pages'][1]['outcome'],'duplicate-page')
        q = parse_qs(urlsplit(r['next_request']).query)
        self.assertEqual(q, {'verb':['ListRecords'], 'resumptionToken':['frag+/=% &:雪']})

    def test_replay_after_bad_token(self):
        r = self.run_input(json.loads((self.folder / 'bad-token.json').read_text()))
        self.assertEqual(r['windows'][0]['state'],'restart')
        self.assertEqual(r['checkpoint']['until'],'2026-09-01')
        self.assertEqual(r['next_request'],self.full['windows'][0]['pages'][0]['url'])

    def test_old_attempt_changes_remain_unconfirmed(self):
        self.change_xml('first.xml',lambda x: setattr(x.find('.//{http://purl.org/dc/elements/1.1/}title'),'text','Observed before restart'))
        r = self.run_input(self.full)
        self.assertEqual(sum(not v['in_completed_attempt'] for v in r['changes']),1)
        self.assertEqual(len(r['conflicts'][0]['fingerprints']),3)

    def test_expiration_inclusive(self):
        self.change_xml('first.xml',lambda x:x.find('.//'+OAI+'resumptionToken').set('expirationDate',CLOCK))
        r = self.run_input(self.incomplete)
        self.assertEqual(r['windows'][0]['state'],'expired-restart')
        self.assertEqual(r['next_request'],self.full['windows'][0]['pages'][0]['url'])

    def test_cursor_and_estimate_are_advisory(self):
        def alter(root):
            token=root.find('.//'+OAI+'resumptionToken')
            token.set('cursor','1000')
            token.set('completeListSize','1')
        self.change_xml('first.xml',alter)
        self.assertEqual(self.run_input(self.incomplete)['windows'][0]['state'],'continue')

    def test_no_skipped_or_extra_arguments(self):
        for replacement in ['https://other.invalid/oai?verb=ListRecords',
                            self.full['windows'][0]['pages'][0]['url']+'&verb=ListRecords',
                            self.full['windows'][0]['pages'][0]['url']+'&from=2026-09-01',
                            self.full['windows'][0]['pages'][2]['url']+'&metadataPrefix=oai_dc']:
            with self.subTest(url=replacement), self.assertRaises(InputError):
                temp=deepcopy(self.full)
                temp['windows'][0]['pages'][2]['url']=replacement
                self.run_input(temp)

    def test_missing_terminal_token(self):
        def alter(x):
            el=x.find(OAI+'ListRecords')
            el.remove(el.find(OAI+'resumptionToken'))
        self.change_xml('terminal.xml',alter)
        with self.assertRaisesRegex(InputError,'terminal token'):
            self.run_input(self.full)

    def test_no_records_on_continuation_not_completion(self):
        self.change_xml('expired.xml',lambda x:x.find(OAI+'error').set('code','noRecordsMatch'))
        with self.assertRaisesRegex(InputError,'protocol error'):
            self.run_input(self.full)

    def test_reject_mismatched_response_scope(self):
        self.change_xml('first.xml',lambda x:x.find(OAI+'request').set('set','unrelated'))
        with self.assertRaisesRegex(InputError,'response arguments'):
            self.run_input(self.full)

    def test_no_skipping_open_window(self):
        self.incomplete['windows'].append(self.full['windows'][1])
        with self.assertRaisesRegex(InputError,'incomplete preceding window'):
            self.run_input(self.incomplete)

    def test_reject_checkpoint_stream_or_gap(self):
        for key,val in [('set','art'),('metadataPrefix','mods'),('baseURL','https://other.invalid/oai')]:
            with self.subTest(key=key), self.assertRaisesRegex(InputError,'another stream'):
                spec=deepcopy(self.full)
                spec['checkpoint']['scope'][key]=val
                self.run_input(spec)
        self.full['windows'][1]['from']='2026-09-03'
        with self.assertRaisesRegex(InputError,'overlap'):
            self.run_input(self.full)

    def test_reject_records_outside_window(self):
        self.change_xml('terminal.xml',lambda x:setattr(x.find('.//'+OAI+'datestamp'),'text','2026-09-04'))
        with self.assertRaisesRegex(InputError,'outside the window'):
            self.run_input(self.full)

    def test_open_day_is_not_settled(self):
        self.change_xml('overlap.xml',lambda x:setattr(x.find(OAI+'responseDate'),'text','2026-09-04T23:59:59Z'))
        r = self.run_input(self.full)
        self.assertEqual(r['checkpoint']['until'],'2026-09-02')
        self.assertEqual(r['windows'][1]['state'],'unsettled-restart')

    def test_empty_journal_prompts_exact_initial_request(self):
        self.incomplete['windows'][0]['pages']=[]
        self.assertEqual(self.run_input(self.incomplete)['next_request'],
                         self.full['windows'][0]['pages'][0]['url'])

    def test_reject_invalid_time_and_mixed_precision(self):
        for val in ['2026-99-09','2026-09-01T00:00:00Z']:
            with self.subTest(value=val), self.assertRaises(ValueError):
                self.incomplete['windows'][0]['from']=val
                self.run_input(self.incomplete)

    def test_real_zenodo_empty_and_one_second(self):
        for name, clk, until in [('empty','2026-12-02T18:47:54Z',None),
                                 ('one-second','2026-12-02T18:50:44Z','2024-12-13T02:05:00Z')]:
            folder=HERE/'demo/zenodo'
            r=audit(folder/(name+'.json'),clk,until)
            self.assertEqual(r,json.loads((folder/(name+'-receipt.json')).read_text()))
            self.assertTrue(r['windows'][0]['coverage_commit'])
            self.assertEqual(r['repository']['deletedRecord'],'no')

    def test_cli_failure_leaves_existing_receipt(self):
        path = self.folder/'delivered.json'
        path.write_text('previous')
        manifest=self.folder/'completed.json'
        manifest.write_text('{')
        proc=subprocess.run([sys.executable,'-B',str(HERE/'turnback.py'),str(manifest),'--out',str(path)],
                            capture_output=True,text=True)
        self.assertEqual(proc.returncode,2)
        self.assertIn('journal rejected',proc.stderr)
        self.assertEqual(path.read_text(),'previous')


if __name__ == '__main__':
    unittest.main()

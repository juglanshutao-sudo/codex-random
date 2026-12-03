"""Regressions from the independent V1 field and integration reviews."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from turnback import audit, InputError, OAI

ROOT = Path(__file__).parent
ASOF = '2026-09-09T10:20:00Z'


class ReviewedRecovery(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        shutil.copytree(ROOT/'demo/interruption', self.path, dirs_exist_ok=True)
        self.full = json.loads((self.path/'completed.json').read_text())
        self.w = self.full['windows'][0]
        self.full['windows'] = [self.w]
        self.orig = self.w['pages'].copy()
        self.j = self.path/'journal.json'

    def go(self, clock=ASOF):
        self.j.write_text(json.dumps(self.full))
        return audit(self.j, clock)

    def modify(self, filename, callback):
        path = self.path/filename
        root=ET.parse(path).getroot()
        callback(root)
        ET.ElementTree(root).write(path, encoding='utf-8')

    def expiry(self):
        self.modify('first.xml', lambda r:r.find('.//'+OAI+'resumptionToken').set(
            'expirationDate', '2026-09-09T10:13:00Z'))

    def test_expired_first_request_can_be_appended_then_finished(self):
        self.expiry()
        self.w['pages'] = self.orig[:1]
        start = self.go()['next_request']
        self.assertEqual(start, self.orig[0]['url'])
        for fn in ('restart.xml','terminal.xml'):
            self.modify(fn, lambda r:setattr(r.find(OAI+'responseDate'),'text','2026-09-09T10:14:00Z'))
        self.w['pages'].extend([dict(url=start, response='restart.xml'),self.orig[-1]])
        r=self.go()
        self.assertEqual(r['windows'][0]['accepted_attempt'],2)
        self.assertEqual(r['checkpoint']['until'],self.w['until'])
        self.assertEqual([s['attempt'] for d in r['changes'] if d['identifier'].endswith('canal')
                          for s in d['seen']], [1,2])

    def test_historical_continuation_before_expiry_survives_later_replay(self):
        self.expiry()
        self.w['pages']=self.orig[:1]+self.orig[2:]
        r=self.go()
        self.assertEqual(r['windows'][0]['pages'][1]['outcome'],'restart')
        self.assertTrue(r['windows'][0]['coverage_commit'])

    def test_expiry_does_not_authorize_early_restart(self):
        self.expiry()
        self.w['pages']=[self.orig[0],self.orig[-2]]
        with self.assertRaisesRegex(InputError,'expected chain'):
            self.go()

    def test_bad_token_can_reopen_with_byte_identical_initial_page(self):
        self.w['pages']=self.orig[:1]+[self.orig[2],self.orig[0]]
        r=self.go()
        self.assertEqual(r['windows'][0]['pages'][-1]['attempt'],2)
        self.assertEqual(r['windows'][0]['state'],'continue')

    def test_unsettled_then_historical_retry(self):
        self.w=self.full['windows'][0]=json.loads((self.path/'completed.json').read_text())['windows'][1]
        self.full.pop('checkpoint')
        shutil.copyfile(self.path/'overlap.xml',self.path/'early.xml')
        self.modify('early.xml',lambda r:setattr(r.find(OAI+'responseDate'),'text','2026-09-04T23:59:59Z'))
        old=self.w['pages'][0]
        self.w['pages']=[dict(old,response='early.xml')]
        pending=self.go()
        self.assertIsNone(pending['checkpoint'])
        self.w['pages'].append(dict(url=pending['next_request'],response='overlap.xml'))
        output=self.go()
        self.assertEqual(output['windows'][0]['accepted_attempt'],2)
        self.assertEqual(output['checkpoint']['until'],'2026-09-04')

    def test_foreign_active_or_tombstone_and_deleted_policy(self):
        self.full=json.loads((self.path/'completed.json').read_text())
        raw=(self.path/'overlap.xml').read_bytes()
        for idx in (0,1):
            with self.subTest(index=idx):
                (self.path/'overlap.xml').write_bytes(raw)
                self.modify('overlap.xml',lambda r:setattr(r.findall('.//'+OAI+'setSpec')[idx],'text','maps-other'))
                with self.assertRaisesRegex(InputError,'no membership'):
                    self.go()
        (self.path/'overlap.xml').write_bytes(raw)
        self.modify('identify.xml',lambda r:setattr(r.find('.//'+OAI+'deletedRecord'),'text','no'))
        with self.assertRaisesRegex(InputError,'contradicts Identify'):
            self.go()

    def test_future_dates_cannot_certify_coverage(self):
        with self.assertRaisesRegex(InputError,'later than the replay clock'):
            self.go('2026-09-09T10:12:36Z')
        with self.assertRaisesRegex(InputError,'checkpoint has not settled'):
            self.go('2026-09-01T00:00:00Z')

    def test_cli_protects_input_aliases_and_replaces_valid_report(self):
        self.go()
        args=[sys.executable,'-B',str(ROOT/'turnback.py'),str(self.j),'--as-of',ASOF,'--out']
        for raw in [self.j,self.path/'identify.xml',self.path/'restart.xml']:
            before=raw.read_bytes()
            alias=self.path/'hardlink'
            symbol=self.path/'symlink'
            os.link(raw,alias)
            symbol.symlink_to(raw)
            for out in (raw,alias,symbol):
                with self.subTest(raw=raw.name,out=out.name):
                    res=subprocess.run(args+[str(out)],capture_output=True)
                    self.assertEqual(res.returncode,2)
                    self.assertEqual(raw.read_bytes(),before)
            alias.unlink()
            symbol.unlink()
        out=self.path/'out.json'
        out.write_text('replace')
        subprocess.run(args+[str(out)],check=True)
        self.assertEqual(json.loads(out.read_text())['checkpoint']['until'],self.w['until'])

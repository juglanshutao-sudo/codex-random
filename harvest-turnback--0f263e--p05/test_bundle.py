from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import run, PIPE
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

from turnback import audit

ROOT = Path(__file__).parent
SRC = ROOT/'demo/interruption'
CLOCK = '2026-09-09T10:13:00Z'
class BundleRecovery(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.complete=json.loads((SRC/'completed.json').read_text())

    def step(self, journal, archive, response, url, *extra):
        return run([sys.executable,'-B',str(ROOT/'recover.py'),str(journal),'--out',str(archive),
                    '--reply',str(response),'--request-url',url,'--as-of',CLOCK,*extra],
                   stdout=PIPE,stderr=PIPE,text=True)

    def test_three_steps_detached_in_new_workspace(self):
        journal=SRC/'incomplete.json'
        original=journal.read_bytes()
        chain=self.complete['windows'][0]['pages'][2:]
        for i,entry in enumerate(chain):
            archive=self.folder/f'commit-{i}.zip'
            result=self.step(journal,archive,SRC/entry['response'],entry['url'])
            self.assertEqual(result.returncode,0,result.stderr)
            folder=self.folder/f'extracted{i}'
            with ZipFile(archive) as z:
                z.extractall(folder)
            journal=folder/'journal.json'
            self.assertEqual(json.loads((folder/'receipt.json').read_text()),audit(journal,CLOCK))
            transfer=json.loads(result.stdout)
            self.assertEqual(transfer,json.loads((folder/'transfer.json').read_text()))
            self.assertEqual(transfer['state'],('restart','continue','terminal')[i])
            paths=[p['response'] for w in json.loads(journal.read_text())['windows'] for p in w['pages']]
            self.assertTrue(all(p.startswith('raw/') and (folder/p).exists() for p in paths))
            self.assertEqual(paths[0],paths[1])
        self.assertEqual(transfer['checkpoint']['until'],'2026-09-02')
        self.assertEqual(transfer['unique_versions_after'],2)
        self.assertEqual((SRC/'incomplete.json').read_bytes(),original)
        # Advance the closed window using the inclusive edge.
        nxt=self.complete['windows'][1]
        entry=nxt['pages'][0]
        out=self.step(journal,self.folder/'advance.zip',SRC/entry['response'],entry['url'],'--next-until',nxt['until'])
        self.assertEqual(out.returncode,0,out.stderr)
        transfer=json.loads(out.stdout)
        self.assertEqual((transfer['action'],transfer['checkpoint']['until'],transfer['conflict_groups_after']),
                         ('advance','2026-09-04',1))
        self.assertEqual(parse_qs(urlsplit(transfer['request_url']).query)['from'],['2026-09-02'])

    def test_mismatched_url_or_xml_publishes_nothing(self):
        entry=self.complete['windows'][0]['pages'][2]
        for url,file in [(entry['url']+'&set=maps','expired.xml'),(entry['url'],'overlap.xml')]:
            out=self.folder/'absent.zip'
            result=self.step(SRC/'incomplete.json',out,SRC/file,url)
            self.assertEqual(result.returncode,2)
            self.assertFalse(out.exists())

    def test_concurrent_publish_exactly_one_survives(self):
        entry=self.complete['windows'][0]['pages'][2]
        out=self.folder/'only.zip'
        def attempt(_):
            return self.step(SRC/'incomplete.json',out,SRC/'expired.xml',entry['url']).returncode
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(attempt,range(2))),[0,2])
        with ZipFile(out) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(json.loads(z.read('transfer.json'))['state'],'restart')

    def test_repeat_will_not_overwrite_existing_artifact(self):
        entry=self.complete['windows'][0]['pages'][2]
        out=self.folder/'stored.zip'
        out.write_bytes(b'previous')
        result=self.step(SRC/'incomplete.json',out,SRC/'expired.xml',entry['url'])
        self.assertEqual(result.returncode,2)
        self.assertEqual(out.read_bytes(),b'previous')

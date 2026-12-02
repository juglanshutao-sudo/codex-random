import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from shutil import copytree

import fallout as f

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / 'demo'


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.old = self.base / 'old'
        self.new = self.base / 'new'
        copytree(DEMO / 'old', self.old)
        copytree(DEMO / 'new', self.new)

    def rows(self, locale='fr'):
        return [r for r in f.compare(self.old, self.new)['slots'] if r['locale'] == locale]

    def append(self, release, file, body):
        with (release / 'client' / file).open('a') as fp:
            fp.write('\n' + body + '\n')

    def test_accounting(self):
        matrix = f.compare(self.old, self.new)['matrix']
        self.assertEqual([[r[k] for k in f.OUTCOMES] for r in matrix], [[1,1,1,1,4,0],[3,0,1,1,3,0]])
        row = next(r for r in self.rows() if r['msgid'] == 'Try again')
        self.assertEqual((row['prior']['context'], row['old'],row['new']), ('button','translated','fuzzy'))
        self.assertTrue(row['new_po']['line'] > 0)
        self.assertEqual(next(r for r in self.rows() if r['msgid']=='Notice')['outcome'], 'retained')

    def test_split_claim(self):
        self.append(self.new, 'client.pot', '#| msgctxt "button"\n#| msgid "Retry"\nmsgid "Another retry"\nmsgstr ""')
        rows = [r for r in self.rows() if r['msgid'] in ('Try again','Another retry')]
        self.assertEqual([r['link'] for r in rows], ['shared_previous'] * 2)
        self.assertTrue(all(r['old'] is None for r in rows))

    def test_collision_with_exact(self):
        self.append(self.new, 'client.pot','msgctxt "button"\nmsgid "Retry"\nmsgstr ""')
        row = next(r for r in self.rows() if r['msgid'] == 'Try again')
        self.assertEqual(row['link'],'shared_previous')

    def test_missing_locale(self):
        (self.new / 'client/fr.po').unlink()
        self.assertTrue(all(r['new'] == 'missing_catalog' for r in self.rows()))
        self.assertEqual(sum(r['outcome']=='regression' for r in self.rows()), 5)

    def test_changed_plural(self):
        p = self.new / 'client/fr.po'
        p.write_text(p.read_text().replace('n > 1','n != 1'))
        self.assertEqual([r['link'] for r in self.rows() if r['slot'] is not None], ['plural_rule_changed']*2)

    def test_first_plural_empty(self):
        p = self.new / 'client/fr.po'
        p.write_text(p.read_text().replace('msgstr[0] "fichier"', 'msgstr[0] ""'))
        self.assertEqual([r['new'] for r in self.rows() if r['slot'] is not None], ['first_plural_empty']*2)

    def test_obsolete(self):
        self.append(self.new, 'fr.po','#~ msgid "New account"\n#~ msgstr "vestige"')
        self.assertEqual(next(r for r in self.rows() if r['msgid'] == 'New account')['new'],'empty')

    def test_domain_isolation(self):
        for release in (self.new,self.old):
            copytree(release/'client',release/'agent')
            (release/'agent/client.pot').rename(release/'agent/agent.pot')
        self.assertEqual(len(f.compare(self.old,self.new)['matrix']),4)

    def test_duplicate_key_and_invalid_syntax(self):
        self.append(self.new, 'fr.po','msgid "Bad"\nmsgstr invalid')
        with self.assertRaisesRegex(f.CatalogError, 'fr.po.*line'): self.rows()
        (self.new/'client/fr.po').write_bytes((self.old/'client/fr.po').read_bytes())
        self.append(self.new, 'fr.po','msgid "Recent files"\nmsgstr ""')
        with self.assertRaisesRegex(f.CatalogError, 'duplicate'): self.rows()

    def test_cli(self):
        for old,new,gate,expected in [(self.old,self.new,'regression',1),(self.old,self.old,'regression',0),
                                       (self.old,self.old,'all-gaps',1),(self.old,self.new,'report',0),
                                       (self.old,self.base/'typo','regression',2)]:
            run = subprocess.run([sys.executable,str(ROOT/'fallout.py'),old,new,'--gate',gate,'--format','json'],
                                 capture_output=True,text=True)
            self.assertEqual(run.returncode, expected,run.stderr)
            if expected==2: self.assertTrue(run.stderr.startswith('catalog error:'))
            else: self.assertEqual(json.loads(run.stdout)['schema'],1)

    def test_hello(self):
        result = f.compare(DEMO/'hello/2.10',DEMO/'hello/2.12.1')
        self.assertEqual([result['matrix'][0][k] for k in f.OUTCOMES], [4,0,26,2,14,0])
        self.assertTrue(all(r['link']=='previous' for r in result['slots'] if r['outcome']=='regression'))


if __name__ == '__main__':
    unittest.main()

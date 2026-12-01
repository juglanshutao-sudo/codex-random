from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class PressTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.book = Path(self.tmp.name)/'working.json'

    def cli(self, *args, good=True):
        r = subprocess.run([sys.executable, str(ROOT/'press.py'), *map(str,args)], capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, good, r.stderr)
        return r.stdout if good else r.stderr

    def own(self, lines=('A','B','A','D','E','F')):
        src = self.book.with_suffix('.txt')
        src.write_text('\n'.join(lines)+'\n', encoding='utf-8')
        self.cli('new', self.book, '--lines', src, '--title','Three windows')
        
    def test_duplicate_spelling_and_closed_form(self):
        self.own()
        self.cli('edit',self.book,'L3','A changed')
        self.assertEqual(self.cli('read',self.book).splitlines(), [
            'Three windows','','A','B','A changed','D','','B','E','D','F','','E','A changed','F','A'])
        rows=json.loads(self.cli('trace',self.book,'L3','--json'))
        self.assertEqual([(r['position'],r['source']) for r in rows],[('1.3','L3'),('3.2','L3')])

    def test_variant_reopen_rejoin(self):
        self.own()
        self.cli('vary',self.book,'2.1','B?', '--why','Doubt in the echo')
        self.cli('edit',self.book,'L2','B!')
        rows=json.loads(self.cli('trace',self.book,'2.1','--json'))
        self.assertEqual([r['text'] for r in rows],['B!','B?'])
        self.assertEqual(rows[1]['variant']['against'],'B')
        self.cli('rejoin',self.book,'2.1')
        self.assertEqual(self.cli('read',self.book).count('B!'),2)
        
    def test_seed_lock_and_bytes(self):
        self.cli('new',self.book,'--theme','ferry','--seed','7')
        other=self.book.with_name('second.json')
        self.cli('new',other,'--theme','ferry','--seed','7')
        self.assertEqual(self.book.read_bytes(),other.read_bytes())
        self.cli('edit',self.book,'L2','The cherry-red chain.')
        self.cli('lock',self.book,'L1')
        old = json.loads(self.cli('trace',self.book,'L1','--json'))[0]['text']
        self.cli('reseed',self.book,'8')
        self.assertEqual(json.loads(self.cli('trace',self.book,'L1','--json'))[0]['text'],old)
        self.assertEqual(self.cli('read',self.book).count('The cherry-red chain.'),2)

    def test_reject_bad_input_and_export_alias(self):
        self.own()
        before=self.book.read_bytes()
        self.cli('vary',self.book,'4.1','bad','--why','past the end',good=False)
        self.cli('export',self.book,self.book,'--format','html',good=False)
        self.cli('new',self.book,'--theme','ferry',good=False)
        self.assertEqual(before,self.book.read_bytes())
        
    def test_printable_text_and_escaping(self):
        self.own(('<a&b>','B','C','D'))
        dest = self.book.with_suffix('.html')
        self.cli('export',self.book,dest,'--format','html')
        html = dest.read_text()
        self.assertEqual(html.count('&lt;a&amp;b&gt;'),2)
        self.assertIn('@media print', html)
        text=self.book.with_suffix('.out')
        self.cli('export',self.book,text,'--format','text')
        self.assertEqual(text.read_text(),self.cli('read',self.book))

if __name__ == '__main__':
    unittest.main()

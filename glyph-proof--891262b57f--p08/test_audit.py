import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from audit import canonical_cycle,load_rows,run
from fixtures import build

ROOT=Path(__file__).resolve().parent
TSV=ROOT/'examples/phrases.tsv'


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.fonts=self.dir/'fonts'
        build(self.fonts)

    def check(self,sub='equivalent.ttf',tsv=TSV):
        return run(self.fonts/'source.ttf',self.fonts/sub,tsv,self.dir/'receipt')

    def corpus(self,line):
        path=self.dir/'custom.tsv'
        path.write_text(TSV.read_text().splitlines()[0]+'\n'+line+'\n',encoding='utf-8')
        return path

    def test_equivalent(self):
        rows=self.check()['rows']
        self.assertTrue(all(r['first_difference'] is None for r in rows))
        rtl=next(r for r in rows if r['id']=='joining')
        self.assertEqual([g['cluster'] for g in rtl['source']],[1,0])
        self.assertNotEqual(rtl['source'][0]['gid'],rtl['candidate'][0]['gid'])

    def test_ligature(self):
        rows=self.check('lost-liga.ttf')['rows']
        self.assertEqual([d['span'] for d in rows[0]['differences']],[[0,2],[2,4]])
        self.assertFalse(rows[1]['differences'])

    def test_both_missing(self):
        row=self.check(tsv=self.corpus('symbol\t🜁\tZyyy\ten\tltr\t'))['rows'][0]
        self.assertEqual(row['first_difference']['reasons'],['source_notdef','candidate_notdef'])
        self.assertEqual(row['first_difference']['span'],[0,1])

    def test_duplicate_and_invalid_input(self):
        for bad in ['a\tx\tLatn\ten\tltr\tkern=1,','a\t\tLatn\ten\tltr\t',
                    'a\tx\tLatn\ten\tttb\t','a\tx\tLatn\ten\tltr\tkern=99999',
                    'x\tx\tLatn\ten\tltr\t\nx\ty\tLatn\ten\tltr\t']:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                load_rows(self.corpus(bad))

    def test_existing_output(self):
        existing=self.dir/'receipt'
        existing.mkdir()
        note=existing/'user.txt'
        note.write_text('keep')
        with self.assertRaisesRegex(ValueError,'already exists'): self.check()
        self.assertEqual(note.read_text(),'keep')

    def test_bad_font_cli(self):
        cli=[sys.executable,str(ROOT/'audit.py'),str(TSV),str(self.fonts/'source.ttf'),
             str(TSV),str(self.dir/'bad')]
        result=subprocess.run(cli,capture_output=True)
        self.assertEqual(result.returncode,2)
        self.assertNotIn(b'Traceback',result.stderr)
        self.assertFalse((self.dir/'bad').exists())

    def test_truncated_delivery_exit_code(self):
        for fmt in ('source.ttf', 'equivalent.woff'):
            raw=(self.fonts/fmt).read_bytes()
            for length in (7,50,300,700):
                with self.subTest(fmt=fmt,length=length):
                    broken=self.dir/f'truncated-{length}-{fmt}'
                    broken.write_bytes(raw[:length])
                    out=self.dir/'partial-report'
                    cmd=[sys.executable,str(ROOT/'audit.py'),str(self.fonts/'source.ttf'),
                         str(broken),str(TSV),str(out)]
                    proc=subprocess.run(cmd,capture_output=True,text=True)
                    self.assertEqual(proc.returncode,2,proc.stderr)
                    self.assertNotIn('Traceback',proc.stderr)
                    self.assertFalse(out.exists())

    def test_visible_span_measurement(self):
        self.check('lost-liga.ttf')
        html=(self.dir/'receipt/proof.html').read_text()
        self.assertIn('区间前移 X',html)
        self.assertIn('title="21/200 em">0.105',html)
        self.assertNotIn('字形 1 偏移',html)

    def test_visible_anchor_measurement(self):
        self.check('lost-anchor.ttf')
        html=(self.dir/'receipt/proof.html').read_text()
        self.assertIn('字形 2 偏移 X',html)
        self.assertIn('字形 2 偏移 Y',html)

    def test_rotation(self):
        import random
        rng=random.Random(618)
        for _ in range(100):
            a=[rng.randrange(4) for _ in range(rng.randint(1,60))]
            self.assertEqual(canonical_cycle(a),min(tuple(a[i:]+a[:i]) for i in range(len(a))))

    def test_escapes_html(self):
        self.check(tsv=self.corpus('injection\t</script>\tLatn\ten\tltr\t'))
        html=(self.dir/'receipt/proof.html').read_text()
        self.assertIn('&lt;/script&gt;',html)


if __name__=='__main__': unittest.main()

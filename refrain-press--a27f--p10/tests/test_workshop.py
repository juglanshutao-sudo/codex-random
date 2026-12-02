from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ProofTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        self.book=self.dir/'draft.json'
        self.sheet=self.dir/'proof.tsv'
        self.press('new',self.book,'--theme','ferry','--seed','7')
        self.press('proof',self.book,self.sheet)

    def press(self,*args,ok=True):
        r=subprocess.run([sys.executable,'-B',str(ROOT/'press.py'),*map(str,args)],text=True,capture_output=True)
        self.assertEqual(r.returncode==0,ok,r.stderr)
        return r.stdout if ok else r.stderr

    def change(self,pos,action,text,reason=''):
        lines=self.sheet.read_text().splitlines()
        for i,row in enumerate(lines):
            if row.startswith(pos+'\t'):
                lines[i]='\t'.join(row.split('\t')[:2]+[action,text,reason])
                break
        else:
            self.fail('missing position '+pos)
        self.sheet.write_text('\n'.join(lines)+'\n')

    def test_preview_then_apply_shared_and_local(self):
        old=self.book.read_bytes()
        self.change('1.2','source','I hear a footstep.')
        self.change('2.1','variant','Was that a footstep?','The speaker questions the echo.')
        preview=self.press('collate',self.book,self.sheet)
        self.assertIn('1.2',preview)
        self.assertIn('2.1',preview)
        self.assertEqual(self.book.read_bytes(),old)
        applied=self.press('collate',self.book,self.sheet,'--apply')
        self.assertIn('Saved',applied)
        self.assertEqual(self.press('read',self.book).count('footstep'),2)
        self.assertIn('Was that a footstep?',self.press('trace',self.book,'L2'))
        self.assertIn('stale',self.press('collate',self.book,self.sheet,'--apply',ok=False))

    def test_source_conflict_atomic(self):
        old=self.book.read_bytes()
        self.change('1.2','source','One.')
        self.change('2.1','source','Two.')
        self.assertIn('L2',self.press('collate',self.book,self.sheet,'--apply',ok=False))
        self.assertEqual(old,self.book.read_bytes())

    def test_quiet_mistake_and_incomplete_sheet_rejected(self):
        self.change('1.2','keep','I meant to edit this.')
        self.assertIn('keep',self.press('collate',self.book,self.sheet,ok=False))
        rows=self.sheet.read_text().splitlines()
        self.sheet.write_text('\n'.join(rows[:-1])+'\n')
        self.assertIn('positions',self.press('collate',self.book,self.sheet,ok=False))

    def test_editor_strips_empty_trailing_reason(self):
        self.sheet.write_text('\n'.join(row.rstrip() for row in self.sheet.read_text().splitlines())+'\n')
        self.assertIn('No changes',self.press('collate',self.book,self.sheet))

    def test_rejoin_reads_new_mother(self):
        self.press('vary',self.book,'2.1','Whose river?','--why','Question.')
        other=self.dir/'v2.tsv'
        self.press('proof',self.book,other)
        self.sheet=other
        self.change('1.2','source','Our river.')
        self.change('2.1','rejoin','Whose river?')
        self.press('collate',self.book,other,'--apply')
        self.assertEqual(self.press('read',self.book).count('Our river.'),2)

if __name__=='__main__':
    unittest.main()

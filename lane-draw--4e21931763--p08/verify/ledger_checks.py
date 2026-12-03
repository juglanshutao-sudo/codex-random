"""Recompute checksums when mutating files, to exercise semantic checks beyond file damage."""
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lane_draw import main, reopen
from ledger import uid


class LedgerChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir=Path(self.temp.name)
        self.first=ROOT/'data/club-r01.json'
        self.second=self.dir/'r2'
        self.third=self.dir/'r3'
        self.cli('scratch',self.first,self.second,'A01','A02')
        self.cli('reseed',self.second,self.third)

    def cli(self,*args):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            main([str(x) for x in args])

    def write(self, book):
        file=self.dir/'mutated'
        file.write_text(json.dumps({'sha256':uid(book),'book':book}))
        return file

    def test_malformed_snapshots(self):
        original=reopen(self.first)
        cases=[
          (['entries',0,'cs'],True), (['entries',0,'name'],[]),
          (['entries',1,'id'],'A01'), (['entries',1,'line'],2), (['lots','NT','source'],'manual'),
          (['lots','NT','ids'],original['lots']['NT']['ids'][::-1]),
          (['lots','58.01','ids'],['A02','A02']), (['heats'],327), (['slots','A01','lane'],6),
          (['slots','A01','rank'],False), (['withdrawn'],['Z']), (['parent'],'0'*64),
          (['rules'],'future'), (['event'],None), (['max_heats'],2), (['changes'],[None])]
        for path,value in cases:
            with self.subTest(path=path):
                book=copy.deepcopy(original)
                field=book
                for part in path[:-1]:
                    field=field[part]
                field[path[-1]]=value
                file=self.write(book)
                with self.assertRaises(SystemExit) as failure:
                    self.cli('export',file,self.dir/'out')
                self.assertEqual(failure.exception.code,2)
                self.assertFalse((self.dir/'out').exists())

    def test_chain(self):
        self.cli('audit',self.first,self.second,self.third)
        for files in [(self.second,), (self.first,self.third), (self.first,self.second,self.second)]:
            with self.assertRaises(SystemExit):
                self.cli('audit',*files)
        for field in ['changes','event','parent']:
            book=reopen(self.second)
            if field=='changes':
                book[field].pop()
            elif field=='event':
                book[field]+=' changed'
            else:
                book[field]='0'*64
            changed=self.write(book)
            # All three are locally consistent; the predecessor contains the distinguishing evidence.
            reopen(changed)
            with self.assertRaises(SystemExit):
                self.cli('audit',self.first,changed)

    def test_modern_originals_and_redraw(self):
        path = ROOT/'data/history'
        books = [path/f'r{i}.json' for i in range(1,5)]
        first, second, third, fourth = [reopen(p) for p in books]
        csv_path, lots_path = ROOT/'data/club.csv', ROOT/'data/club-lots.json'
        self.cli('audit',*books,'--entries',csv_path,'--lots',lots_path)
        self.assertEqual(fourth['lots']['58.01'],first['lots']['58.01'])
        self.assertEqual({row[1] for row in fourth['lot_changes']},{'A25','A26'})
        self.assertEqual({row[0] for row in fourth['changes']},{'A25','A26'})
        for index, action, args in [
            (0,'scratch',['A23','--reason','检录撤回']),
            (1,'reseed',['--reason','确认释放空道']),
            (2,'redraw',['--seed','lanwan-reissued','--reason','俱乐部复核后采用补发种子'])]:
            out=self.dir/f'replay{index}'
            self.cli(action,books[index],out,*args)
            self.assertEqual(reopen(out),reopen(books[index+1]))
        # Byte drift fails even when the CSV or JSON has identical semantics.
        for flag,file in [('--entries',csv_path),('--lots',lots_path)]:
            changed=self.dir/'original'
            changed.write_bytes(file.read_bytes()+b'\n')
            with self.assertRaises(SystemExit):
                self.cli('audit',*books,flag,changed)
        for args in [
                ['redraw',books[1],self.dir/'bad','--seed','other','--reason','pending withdrawal'],
                ['redraw',books[2],self.dir/'bad','--seed',third['seed'],'--reason','same seed'],
                ['audit',self.first,'--lots',lots_path]]:
            with self.assertRaises(SystemExit):
                self.cli(*args)
        # If a seed changes but a two-member group's order happens to stay the same, record it faithfully.
        self.cli('redraw',books[2],self.dir/'same','--seed','draw-2','--reason','same lottery outcome')
        same = reopen(self.dir/'same')
        self.assertEqual(same['changes'],[])
        self.assertEqual(same['lot_changes'],[])
        self.cli('audit',*books[:3],self.dir/'same')
        for key in ['lot_changes','previous_seed','inputs']:
            corrupt=copy.deepcopy(fourth)
            if key=='lot_changes': corrupt[key].pop()
            if key=='previous_seed': corrupt[key]='misreported'
            if key=='inputs': corrupt[key]['official_lots']['reference']+=' changed'
            bad=self.write(corrupt)
            with self.assertRaises(SystemExit):
                self.cli('audit',*books[:3],bad)
        # A different semantically valid official order can only be ruled out with its source.
        corrupt=copy.deepcopy(first)
        corrupt['lots']['58.01']['ids'].reverse()
        from seeding import assign
        corrupt['slots']=assign(corrupt['entries'],6,100,corrupt['lots'])
        bad=self.write(corrupt)
        reopen(bad)
        with self.assertRaises(SystemExit):
            self.cli('audit',bad,'--lots',lots_path)


if __name__=='__main__':
    unittest.main(verbosity=2)

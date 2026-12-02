"""Exercise the normal CLI plus the full supported range of draw shapes, offline."""
import csv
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
from seeding import DISTANCES, LANES, assign, centiseconds, draw, lane_order
from official import compare


class Checks(unittest.TestCase):
    def test_official(self):
        compare()

    def test_shapes(self):
        for n in range(1,103):
            entries = [{'id':str(i),'cs':100+i} for i in range(n)]
            for lanes in LANES:
                for distance in DISTANCES:
                    slots = assign(entries,lanes,distance,{})
                    cells = {(s['heat'],s['lane']) for s in slots.values()}
                    size = (n+lanes-1)//lanes
                    self.assertEqual(len(cells), n)
                    self.assertEqual(set(slots), set(a['id'] for a in entries))
                    for heat in range(1,size+1):
                        actual = [lane for h,lane in cells if h==heat]
                        self.assertTrue((3 if size>1 else 1) <= len(actual) <= lanes)
                        self.assertEqual(set(actual),set(lane_order(lanes)[:len(actual)]))
        for distance, expected in [(100,[4,3,2,4,3,2]), (400,[4,3,4,3,4,3]), (800,[4,3,4,3,4,3]), (1500,[4,3,4,3,4,3])]:
            group = assign([{'id':str(i),'cs':100+i} for i in range(29)],8,distance,{})
            self.assertEqual([v['heat'] for v in list(group.values())[:6]],expected)
        for size,pattern in [(8,[4]),(9,[2,1,2]),(17,[3,2,1])]:
            g=assign([{'id':str(i),'cs':100+i} for i in range(size)],8,100,{})
            if size==8:
                self.assertEqual(g['0']['lane'],pattern[0])
            else:
                self.assertEqual([x['heat'] for x in list(g.values())[:3]],pattern)
        self.assertEqual(lane_order(8),[4,5,3,6,2,7,1,8])
        self.assertEqual(lane_order(10),[4,5,3,6,2,7,1,8,0,9])
        self.assertEqual(lane_order(5),[3,4,2,5,1])

    def test_time_lots(self):
        for text in ['0','0.00','0:00.00','1:60.00','-0.5','NaN','1:1.00','50.123']:
            with self.assertRaises(ValueError):
                centiseconds(text)
        self.assertIsNone(centiseconds('NT'))
        self.assertEqual(centiseconds('1:02.1'),6210)
        entries = [{'id':x,'cs':100} for x in 'ABC']+[{'id':x,'cs':None} for x in 'DE']
        one = draw(entries,'abc',{'1.00':['B','A','C']})
        self.assertEqual(one,draw(entries[::-1],'abc',{'1.00':['B','A','C']}))
        self.assertEqual(list(assign(entries,6,100,one))[:3],list('BAC'))
        for bad in [{'1.00':['B','B','C']},{'2.00':[]},{'NT':['E']}]:
            with self.assertRaises(ValueError):
                draw(entries,'k',bad)

    def test_freeze_revisions_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.cli('freeze',ROOT/'data/club.csv',root/'a','--event','E','--session','S','--lanes','6','--distance','100','--seed','k','--lots',ROOT/'data/club-lots.json','--max-heats','5')
            base = reopen(root/'a')
            self.cli('export', root/'a',root/'x')
            self.cli('export', root/'a',root/'y')
            for name in ['trace.csv','changes.csv','index.html']:
                self.assertEqual((root/'x'/name).read_bytes(),(root/'y'/name).read_bytes())
            ids = [m for m,s in base['slots'].items() if s['heat']==1]
            self.cli('scratch',root/'a',root/'b',*ids[:2])
            second = reopen(root/'b')
            self.assertEqual(base['slots'],second['slots'])
            self.assertEqual(len(second['changes']),2)
            self.cli('reseed', root/'b', root/'c')
            third=reopen(root/'c')
            self.assertEqual(third['lots'],base['lots'])
            self.assertEqual(set(base['slots'])-set(third['slots']),set(ids[:2]))
            self.assertTrue(third['changes'])
            for arguments in [('scratch',root/'b',root/'bad',ids[0]),('scratch',root/'a',root/'bad','unknown'),
                   ('freeze',ROOT/'data/club.csv',root/'bad','--event','E','--session','S','--lanes','6','--distance','100','--max-heats','4'),
                   ('scratch',root/'a',root/'a',ids[0]),('export',root/'a',root/'x')]:
                with self.assertRaises(SystemExit):
                    self.cli(*arguments)
            self.assertFalse((root/'bad').exists())
            self.assertEqual(reopen(root/'a'),base)
            data=json.loads((root/'a').read_text())
            data['book']['slots'][ids[0]]['lane']=42
            (root/'tampered').write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                reopen(root/'tampered')
            for raw in ['id,name,club,time\nA,Ali,C,55\nA,Bee,C,56\n','id,name,club,time\nA,Ali,C,0\n']:
                (root/'bad.csv').write_text(raw)
                with self.assertRaises(SystemExit):
                    self.cli('freeze',root/'bad.csv',root/'bad','--event','E','--session','S','--lanes','6','--distance','100')

    def cli(self,*args):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            main([str(a) for a in args])


if __name__ == '__main__':
    unittest.main(verbosity=2)

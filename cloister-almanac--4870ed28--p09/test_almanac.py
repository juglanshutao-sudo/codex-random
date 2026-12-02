import calendar
from datetime import date,timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import fitz
from cipher import decode,decode_date,encode,encode_date
from journal import LEAVES


class PressTest(unittest.TestCase):
    def test_all_shapes_and_mirrors(self):
        # Golden hand-transcribed forms from the vertical chart, checked independently.
        self.assertEqual(set(encode(1231)),{(0,-3,0,3),(0,-3,2,-3),(-2,-1,0,-3),
                                           (0,1,2,1),(-2,3,0,3)})
        self.assertEqual(decode([(0,3,0,-3),(2,-3,2,-1)]),6)
        for n in range(1,10000):
            self.assertEqual(decode([line[2:]+line[:2] for line in reversed(encode(n))]),n)

    def test_invalid_shapes(self):
        for shape in ([],[(0,-3,0,3)],[(4,-1,3,-1)],encode(3)*2,
                      [(0,-3,0,3),(0,-3,2,-3),(0,-1,2,-1)]):
            with self.assertRaises(ValueError):
                decode(shape)
        with self.assertRaises(ValueError):
            decode_date(2100,encode(229))

    def test_calendar_cycles(self):
        for year in (1,1900,2000,2027,2028,2100,9999):
            d=date(year,1,1)
            for i in range(365+calendar.isleap(year)):
                day=d+timedelta(days=i)
                self.assertEqual(decode_date(year,encode_date(day)),day)
        self.assertEqual(''.join(chr(64+l[3]) for l in LEAVES),'KEEPTHEMARKS')

    def test_cli_and_press(self):
        cli=[sys.executable,str(Path(__file__).with_name('almanac.py'))]
        data=subprocess.check_output(cli+['encode','2028-02-29'])
        self.assertEqual(subprocess.check_output(cli+['decode','2028'],input=data).strip(),b'2028-02-29')
        self.assertNotEqual(subprocess.run(cli+['decode','2027'],input=data,capture_output=True).returncode,0)
        for year,weekday,offset in [(2028,'monday',0),(2100,'sunday',6)]:
            with tempfile.TemporaryDirectory() as target:
                subprocess.run(cli+['publish','--year',str(year),'--week-start',weekday,'--out',target],check=True)
                with fitz.open(Path(target)/'book.pdf') as doc:
                    self.assertEqual(len(doc),14)
                    for month in range(1,13):
                        self.verify_grid(doc[month+1],year,month,offset,35,435,525,49,4.4)
                with fitz.open(Path(target)/'wall.pdf') as doc:
                    for m in range(1,13):
                        x=48+((m-1)%3)*372
                        y=510+((m-1)//3)*245
                        self.verify_grid(doc[0],year,m,offset,x,y,349,28.5,2.95)

    def verify_grid(self,page,year,month,offset,x,y,w,rh,scale):
        # Read actual PDF path operators in each expected cell, including blank positions.
        paths=[d for d in page.get_drawings() if d['type']=='s' and abs(d['width']-.43*scale)<.001]
        for row,week in enumerate(calendar.Calendar(offset).monthdayscalendar(year,month)):
            for col,day in enumerate(week):
                cx=x+(col+.5)*w/7
                cy=y+8+(row+.5)*rh
                visible=[p for p in paths if abs(p['rect'].y0-(cy-3*scale))<.01
                         and cx-2.01*scale <= p['rect'].x0 <=cx+.01]
                if day==0:
                    self.assertFalse(visible)
                    continue
                self.assertEqual(len(visible),1)
                seg=[]
                for item in visible[0]['items']:
                    self.assertEqual(item[0],'l')
                    _,a,b=item
                    seg.append([round((a.x-cx)/scale),round((a.y-cy)/scale),
                                round((b.x-cx)/scale),round((b.y-cy)/scale)])
                self.assertEqual(decode_date(year,seg),date(year,month,day))


if __name__=='__main__':
    unittest.main(verbosity=2)

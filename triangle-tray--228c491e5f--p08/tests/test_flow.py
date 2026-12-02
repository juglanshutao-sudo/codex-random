import csv
import html
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.db = self.d/'session.db'
        self.assertTrue((ROOT/'tray.py').is_file(), 'missing session CLI')
        self.cli('prepare', self.db, '--a', 'Secret <Oak>', '--b', 'Secret Amber', '--people', '13')

    def cli(self, *args, good=True):
        r = subprocess.run([sys.executable, '-B', str(ROOT/'tray.py'), *map(str,args)], capture_output=True, text=True)
        if good: self.assertEqual(r.returncode, 0, r.stderr)
        else: self.assertNotEqual(r.returncode, 0, r.stdout)
        return r.stdout + r.stderr

    def rows(self, where):
        self.cli('print', self.db, where)
        with (where/'staff'/'preparation.csv').open() as f:
            return list(csv.DictReader(f))

    def write_answers(self, rows):
        p = self.d/'input.csv'
        with p.open('w',newline='') as f:
            w = csv.writer(f)
            w.writerow(('card','choice'))
            w.writerows(rows)
        return p

    def test_only_code_cards_serializable_and_reprintable(self):
        first, second = self.d/'one', self.d/'two'
        rows = self.rows(first)
        self.rows(second)
        self.assertEqual(len(rows), 13)
        self.assertEqual(len(list((first/'panel').glob('*.html'))),14)
        for p in (first/'panel').glob('*'):
            content=p.read_bytes()
            self.assertEqual(content, (second/'panel'/p.name).read_bytes())
            for bad in (b'Secret',b'&lt;Oak',b'order=',b'correct=',b'<script',b'file:'):
                self.assertNotIn(bad,content)
        for row in rows:
            s=(first/'panel'/f"{row['card']}.html").read_text()
            for i in range(1,4): self.assertIn(row[f'code{i}'],s)
            for other in rows:
                if other!=row: self.assertNotIn(other['card'],s)
        self.assertIn(html.escape('Secret <Oak>'), (first/'staff'/'preparation.html').read_text())
        self.cli('print',self.db,first,good=False)
        self.cli('prepare',self.db,'--a','x','--b','y','--people','1',good=False)

    def test_an_invalid_batch_never_seals_or_scores(self):
        rows=self.rows(self.d/'print')
        a,b=rows[:2]
        path=self.write_answers([(a['card'],a['code1']),(a['card'],a['code2']),(b['card'],a['code1']),('outside','100')])
        msg=self.cli('seal',self.db,path,'--accept-missing',good=False)
        for word in ('重复','本盘','未知'): self.assertIn(word,msg)
        self.cli('report',self.db,good=False)
        self.assertNotIn('p_value',self.cli('check',self.db,self.write_answers([])))

    def test_absent_missing_and_sealed_archive(self):
        rows=self.rows(self.d/'print')
        responses=[]
        for i,r in enumerate(rows[:11]):
            order=r['order']
            pos=next(j for j,v in enumerate(order) if order.count(v)==(1 if i<7 else 2))
            responses.append((r['card'],r[f'code{pos+1}']))
        responses.append((rows[11]['card'],'ABSENT'))
        path=self.write_answers(responses)
        self.cli('seal',self.db,path,good=False)
        self.cli('seal',self.db,path,'--accept-missing')
        self.cli('seal',self.db,path,'--accept-missing',good=False)
        report=json.loads(self.cli('report',self.db,'--json'))
        self.assertEqual([report[k] for k in ('invited','valid','correct','absent','missing')],[13,11,7,1,1])
        self.assertEqual(report['critical_correct'],7)
        archive=self.d/'closed.zip'
        self.cli('archive',self.db,archive)
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.read('input/original.csv'),path.read_bytes())
            self.assertEqual(json.loads(z.read('results/report.json')),report)
            self.assertEqual(len(list(csv.DictReader(z.read('results/ledger.csv').decode().splitlines()))),13)
        self.cli('archive',self.db,archive,good=False)

    def test_zero_returns_does_not_make_a_statistical_claim(self):
        path=self.write_answers([])
        self.cli('seal',self.db,path,'--accept-missing')
        report=json.loads(self.cli('report',self.db,'--json'))
        self.assertIsNone(report['p_exact'])
        self.assertEqual(report['missing'],13)
        self.assertEqual(report['decision'],'no_data')

    def test_received_invalid_ballots_are_audited_separately(self):
        rows=self.rows(self.d/'print')
        path=self.d/'intake.csv'
        marked=f"{rows[5]['code1']} / {rows[5]['code2']}"
        def write(note):
            with path.open('w',newline='',encoding='utf-8-sig') as f:
                w=csv.writer(f)
                w.writerow(('card','choice','status','reason'))
                for i,row in enumerate(rows[:5]):
                    count=1 if i<4 else 2
                    pos=next(j for j,v in enumerate(row['order'],1) if row['order'].count(v)==count)
                    w.writerow((row['card'],row[f'code{pos}'],'',''))
                w.writerow((rows[5]['card'],marked,'INVALID',note))
                w.writerow((rows[6]['card'],'','INVALID','已回空白'))
                w.writerow((rows[7]['card'],'ABSENT','',''))
        write('')
        self.assertIn('原因',self.cli('seal',self.db,path,'--accept-missing',good=False))
        write('双勾')
        check=self.cli('check',self.db,path)
        self.assertIn('已回无效 2',check)
        self.assertNotIn('答对',check)
        self.cli('seal',self.db,path,'--accept-missing')
        report=json.loads(self.cli('report',self.db,'--json'))
        self.assertEqual([report[k] for k in ('invited','returned','valid','invalid','absent','missing','correct','p_exact')],[13,7,5,2,1,5,4,'11/243'])
        self.cli('archive',self.db,self.d/'closed.zip')
        with zipfile.ZipFile(self.d/'closed.zip') as z:
            self.assertEqual(z.read('input/original.csv'),path.read_bytes())
            ledger=list(csv.DictReader(z.read('results/ledger.csv').decode().splitlines()))
            self.assertEqual([(x['choice'],x['outcome'],x['reason']) for x in ledger[5:7]],[(marked,'INVALID','双勾'),('','INVALID','已回空白')])

    def test_staff_identification_and_sample_key_are_in_repeated_header(self):
        self.rows(self.d/'print')
        markup=(self.d/'print/staff/preparation.html').read_text()
        header=markup.split('<thead>',1)[1].split('</thead>',1)[0]
        for needle in ('仅工作人员','Secret &lt;Oak&gt;','Secret Amber'):
            self.assertIn(needle,header)

    def test_each_detached_cup_label_carries_its_own_card_and_correct_position(self):
        rows=self.rows(self.d/'print')
        path=self.d/'print/staff/cup-labels.html'
        self.assertTrue(path.is_file(),"缺少可裁杯签")
        markup=path.read_text()
        self.assertNotIn('Secret',markup)
        self.assertEqual(markup.count('class="label-sheet"'),2)
        for row in rows:
            for i,pos in enumerate("左中右",1):
                self.assertIn(f'<small>{row["card"]}</small><b>{pos} {row[f"code{i}"]}</b>',markup)
        self.cli('print',self.db,self.d/'reprint')
        self.assertEqual(path.read_bytes(),(self.d/'reprint/staff/cup-labels.html').read_bytes())

if __name__=='__main__': unittest.main()

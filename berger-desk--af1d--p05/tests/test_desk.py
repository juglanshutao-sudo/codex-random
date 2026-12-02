import csv
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import berger


class PublishedTables(unittest.TestCase):
    def test_all_fide_positions(self):
        rows = (ROOT / 'tests/fide-berger.txt').read_text().splitlines()
        positions = 0
        for row in rows:
            size, rnd, *pairs = row.split()
            expected = [tuple(map(int, p.split('-'))) for p in pairs]
            self.assertEqual(berger.schedule(int(size))[int(rnd)], expected, row)
            positions += len(expected)
        self.assertEqual((len(rows), positions), (63, 371))

    def test_all_field_sizes_and_return_cycles(self):
        for n in range(3, 17):
            for cycles in (1, 2):
                rounds = berger.schedule(n, cycles)
                byes = []
                encounters = {}
                for r, boards in rounds.items():
                    seen = []
                    for w, b in boards:
                        seen.append(w)
                        if b is None:
                            byes.append(w)
                        else:
                            seen.append(b)
                            encounters.setdefault(tuple(sorted((w,b))), []).append((w,b))
                    self.assertEqual(sorted(seen), list(range(1,n+1)))
                self.assertEqual(set(encounters), set(itertools.combinations(range(1,n+1),2)))
                self.assertEqual(sorted(byes), sorted(list(range(1,n+1))*cycles) if n%2 else [])
                for legs in encounters.values():
                    self.assertEqual(len(legs), cycles)
                    if cycles == 2:
                        self.assertEqual(legs[0], legs[1][::-1])
            single = list(berger.schedule(n).values())
            double = list(berger.schedule(n,2).values())
            self.assertEqual(double[:len(single)], single[:-2]+single[-2:][::-1])


class Commands(unittest.TestCase):
    def run_cli(self, *args, status=0):
        proc = subprocess.run([sys.executable, str(ROOT/'berger.py'), *map(str,args)],
                              text=True, capture_output=True, cwd=ROOT)
        self.assertEqual(proc.returncode, status, proc.stdout + proc.stderr)
        return proc.stdout

    def test_sheet_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder)/'rounds.csv'
            sheet.write_text(self.run_cli('sheet','data/roster.csv','--cycles','2'))
            rows = list(csv.DictReader(io.StringIO(sheet.read_text())))
            self.assertEqual(len(rows),30)
            report = json.loads(self.run_cli('audit','data/roster.csv',sheet,'--cycles','2','--json'))
            self.assertEqual(report['status'],'provisional')
            self.assertEqual(report['pending_games'],20)
            self.assertTrue(all(p['points']=='0' and p['byes']==2 for p in report['standings']))
            report = json.loads(self.run_cli('audit','data/roster.csv',sheet,'--cycles','2','--json','--require-final',status=1))
            self.assertEqual(report['issues'][-1]['code'],'pending_results')
            self.assertEqual(len(report['standings']),5)

    def test_completed_fixture(self):
        report = json.loads(self.run_cli('audit','data/roster.csv','data/final.csv','--require-final','--json'))
        self.assertEqual(report['status'],'final')
        self.assertEqual([(p['seed'],p['rank'],p['points']) for p in report['standings']],
                         [(1,1,'3'),(3,2,'2.5'),(4,2,'2.5'),(2,4,'1.5'),(5,5,'0.5')])
        self.assertEqual(report['crosstable']['1']['2'],['W½'])
        self.assertEqual(report['crosstable']['2']['1'], ['B½'])

    def test_pending_physical_lines_and_score_history(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder)/'partial.csv'
            lines = (ROOT/'data/final.csv').read_text().splitlines()
            lines[1:] = reversed(lines[1:])
            expected = []
            for i, line in enumerate(lines[1:], 1):
                if len(expected) < 2 and not line.endswith('BYE'):
                    fields = line.split(',')
                    expected.append((i+1, int(fields[0])))
                    lines[i] = ','.join(fields[:3]+['*'])
            sheet.write_text('\n'.join(lines)+'\n')
            report = json.loads(self.run_cli('audit','data/roster.csv',sheet,'--timeline',
                                             '--require-final','--json',status=1))
            self.assertEqual(expected, [(issue['line'], issue['round']) for issue in report['issues']])
            self.assertEqual(report['timeline'][-1]['pending'], 2)
            self.assertEqual(report['timeline'][-1]['standings'],
                             [{k:p[k] for k in ('seed','rank','points')} for p in report['standings']])

    def test_misprints(self):
        report = json.loads(self.run_cli('audit','data/roster.csv','data/misprints.csv','--json',status=1))
        self.assertEqual(report['status'],'invalid')
        issues = {e['code'] for e in report['issues']}
        self.assertTrue({'wrong_colors','wrong_round','duplicate_pair','missing_pair','invalid_result','double_booked'} <= issues)
        self.assertIsNone(report['standings'])

    def test_forfeits_and_row_order(self):
        with tempfile.TemporaryDirectory() as folder:
            roster = Path(folder)/'three.csv'
            sheet = Path(folder)/'events.csv'
            roster.write_text('seed,name\n3,Chen\n1,Ari\n2,Bayo\n')
            sheet.write_text('result,black,white,round\n0F-0F,1,3,3\nBYE,,2,3\n'
                             '0F-1F,2,1,2\nBYE,,3,2\n1F-0F,3,2,1\nBYE,,1,1\n')
            report = json.loads(self.run_cli('audit',roster,sheet,'--json','--require-final'))
            self.assertEqual([p['points'] for p in report['standings']], ['2','0','0'])
            self.assertEqual([p['rank'] for p in report['standings']], [1,2,2])
            self.assertTrue(all(p['forfeits']==2 and p['wins']==0 for p in report['standings']))
            self.assertEqual(report['crosstable']['3']['1'], ['W0F'])
            self.assertEqual(report['crosstable']['2']['1'], ['B+'])

    def test_broken_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder)/'bad.csv'
            sheet.write_text('round,white,black,result\n1,1,2,"bad')
            report = json.loads(self.run_cli('audit','data/roster.csv',sheet,'--json',status=2))
            self.assertIn(':2:', report['message'])

    def test_missing_file_reports_input_error(self):
        r=json.loads(self.run_cli('audit','data/roster.csv','does-not-exist','--json',status=2))
        self.assertEqual(r['status'],'input_error')


if __name__=='__main__':
    unittest.main()

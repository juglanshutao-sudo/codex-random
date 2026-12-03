"""Verify the advertised study against generated artifacts. Run from any directory."""
import csv
from fractions import Fraction as F
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import ledger
from feasibility import pilot


class Study(unittest.TestCase):
    def test_preregistered_and_structural_controls(self):
        roots,degrees,exponents=ledger.load_grid(ROOT/'examples/grid.json')
        for a in roots:
            for n in degrees:
                factors=set()
                for off,t in ledger.targets(a,exponents):
                    _,p,q,bound=ledger.exact_targets(a,n,t)
                    self.assertLessEqual(abs(q-p),bound*F(1,2**53))
                    if p:
                        factors.add(q/p)
                    if a==F(3,8):
                        self.assertEqual(p,q)
                    if n==7 and off in ('+1@10','+1@15'):
                        if a==F(2,7):
                            self.assertGreater(abs((q-p)/p),1)
                        if a==F(1,3):
                            self.assertLess(abs((q-p)/p),F(1,2**52))
                if a==F(1,3):
                    self.assertEqual(len(factors),1)

    def test_pilot_root_and_domain_edges(self):
        old=json.loads((ROOT/'evidence/v0/pilot.json').read_text())
        self.assertEqual(old,[pilot(k) for k in ('3/8','1/3','2/7')])
        for x in [0.,1.,.375]:
            for _,row in ledger.point(F(3,8),7,x):
                self.assertEqual(row['total'],row['storage']+row['evaluation'])
                self.assertEqual(row['total_rel_p'] is None,x==.375)

    def test_precision_ladder(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            proc = subprocess.run([sys.executable,'-B',str(ROOT/'precision.py'),'--grid',
                                   str(ROOT/'examples/grid.json'),'--out',tmp],capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            for name in ('precision.csv','precision.json'):
                self.assertEqual((out/name).read_bytes(),(ROOT/'evidence/v3'/name).read_bytes())
            with (out/'precision.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows),1900)
            # Newton forward differences reconstruct the power coefficients.
            from decimal import Decimal
            for row in rows:
                if row['digits'] != '272':
                    continue
                a,n,t = F(row['root']),int(row['degree']),F(float.fromhex(row['t_hex']))
                diffs = [F(float(c)) for c in ledger.coefficients(a,n)]
                q = 0
                for k in range(n+1):
                    q += math.comb(n,k)*diffs[0]*t**k
                    diffs = [r-l for l,r in zip(diffs,diffs[1:])]
                y = F(Decimal(row['y_decimal']))
                self.assertEqual(ledger.sign(q),int(row['sign_q']))
                self.assertEqual(row['abs_eval_error'],ledger.dec(abs(y-q)))
            summary = json.loads((out/'precision.json').read_text())
            self.assertEqual(summary['272']['wrong_stored_sign'],0)
            self.assertEqual(summary['272']['wrong_original_sign'],69)

    def test_subnormal_exact_json(self):
        x = float.fromhex('0x1p-1074')
        for a in (F(1,3), F(2,7)):
            out = subprocess.check_output([sys.executable,'-B',str(ROOT/'ledger.py'),'point',
                                          '--root',str(a),'--degree','20','--t-hex',x.hex()])
            self.assertLess(len(out), 300_000)
            for row in json.loads(out).values():
                values = {k:ledger.parse_exact(v) for k,v in row.items()}
                self.assertEqual(values['p'],(F(x)-a)**20)
                # Independent exact triangular recurrence on binary coefficients.
                b = [F(float(c)) for c in ledger.coefficients(a,20)]
                self.assertEqual(values['q'],ledger.casteljau(b,F(x)))
                self.assertEqual(values['total'],values['storage']+values['evaluation'])

    def test_replay_and_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            def run(*args):
                return subprocess.run([sys.executable,'-B',str(ROOT/'ledger.py'),*map(str,args)],
                                      capture_output=True,text=True)
            good=run('sweep','--grid',ROOT/'examples/grid.json','--out',path)
            self.assertEqual(good.returncode,0,good.stderr)
            for item in ['points.csv','summary.json','signs.svg']:
                self.assertEqual((path/item).read_bytes(),(ROOT/'evidence/v1'/item).read_bytes())
            with (path/'points.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual(len(rows),760)
            self.assertEqual((path/'strata.csv').read_bytes(),(ROOT/'evidence/v2/strata.csv').read_bytes())
            with (path/'strata.csv').open() as stream:
                strata = list(csv.DictReader(stream))
            self.assertEqual(len(strata),40)
            for group in strata:
                subset = [r for r in rows if all(r[k]==group[k] for k in ('root','degree','method'))]
                self.assertEqual(len(subset),int(group['requested_points']))
                for cat in ('all_agree','storage_changed','evaluation_changed','restored','both_changed'):
                    self.assertEqual(int(group[cat]),sum(r['sign_path']==cat for r in subset))
            self.assertEqual(len(json.loads((path/'summary.json').read_text())['decimal_crosschecks']),12)
            self.assertTrue(ET.parse(path/'signs.svg').getroot().tag.endswith('svg'))
            found=next(r for r in rows if r['root']=='2/7' and r['offset']=='+1@10' and r['degree']=='7')
            replay=run('point','--root',found['root'],'--degree',found['degree'],'--t-hex',found['t_hex'])
            self.assertEqual(replay.returncode,0,replay.stderr)
            results=json.loads(replay.stdout)
            self.assertGreater(F(results['casteljau']['storage_rel_p']),90)
            bad=path/'bad.json'
            bad.write_text('{"roots":["2/0"],"degrees":[4],"exponents":[10]}')
            target=path/'invalid'
            err=run('sweep','--grid',bad,'--out',target)
            self.assertEqual(err.returncode,2)
            self.assertFalse(target.exists())
            self.assertIn('input error',err.stderr)
            for x in ('inf','nan','-0x1p-4','0x1p1'):
                self.assertEqual(run('point','--root','1/3','--degree',3,'--t-hex',x).returncode,2)


if __name__=='__main__':
    unittest.main(verbosity=2)

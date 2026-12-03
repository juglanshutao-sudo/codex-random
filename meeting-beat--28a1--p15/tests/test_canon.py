import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import canon
from audit import inspect


class Workshop(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        for path in (ROOT/'examples').glob('*.json'):
            shutil.copy(path,self.base/path.name)

    def cli(self,name,scene,dest,*extra):
        return subprocess.run([sys.executable,'-B',str(ROOT/name),str(self.base/scene),str(self.base/dest),*extra],capture_output=True,text=True)

    def test_whole_directory_after_failed_render(self):
        path=self.base/'theme.json'
        raw=json.loads(path.read_text())
        raw['theme'][-1]['duration']='1/100000000'
        path.write_text(json.dumps(raw))
        self.assertEqual(self.cli('canon.py','middle.json','work').returncode,2)
        self.assertFalse((self.base/'work').exists())
        self.assertFalse(any(self.base.glob('.canon-*')))
        shutil.copy(ROOT/'examples/theme.json',path)
        self.assertEqual(self.cli('canon.py','middle.json','work').returncode,0)
        self.assertEqual(inspect(self.base/'middle.json',self.base/'work')['scope'],'complete')

    def test_stem_namespace(self):
        for new in ['mix','MiX','b']:
            score=json.loads((ROOT/'examples/theme.json').read_text())
            score['voices'][0]['id']=new
            (self.base/'theme.json').write_text(json.dumps(score))
            result=self.cli('canon.py','middle.json','collision')
            self.assertEqual(result.returncode,2)
            self.assertIn('mix',result.stderr)

    def test_required_files_and_table_mode(self):
        target=self.base/'audit'
        shutil.copytree(ROOT/'demo/middle',target)
        for name in ['mix.wav','A.wav','B.wav','C.wav','ruler.png','performance.mid']:
            path=target/name
            saved=path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(ValueError,name):
                inspect(self.base/'middle.json',target)
            self.assertEqual(inspect(self.base/'middle.json',target,table_only=True)['scope'],'events_only')
            path.write_bytes(saved)
        (target/'echo.csv').write_text((target/'echo.csv').read_text().splitlines()[0]+'\n')
        with self.assertRaisesRegex(ValueError,'回声表'):
            inspect(self.base/'middle.json',target,table_only=True)

    def test_conflict_triangle_and_wrong_witness(self):
        path=self.base/'middle.json'
        scene=json.loads(path.read_text())
        scene['meetings'].append(dict(id='bad-return',note='n13',edge='attack',voices=['C','A']))
        path.write_text(json.dumps(scene))
        run=self.cli('canon.py','middle.json','triangle','--table-only')
        self.assertEqual(run.returncode,3)
        self.assertEqual(inspect(path,self.base/'triangle')['cycle_edges'],3)
        sol=self.base/'triangle/solution.json'
        proof=json.loads(sol.read_text())
        proof['cycle'][0]['delta_s']='0'
        sol.write_text(json.dumps(proof))
        with self.assertRaisesRegex(ValueError,'证书边'):
            inspect(path,self.base/'triangle')

    def test_time_and_components(self):
        self.assertEqual(canon.sample(F(1,2),1),1)
        self.assertEqual(canon.elapsed([(F(0),F(3,7)),(F(2),F(1,6))],F(1000001)), F(6,7)+F(999999,6))
        for name,free,entries in [('free',1,['0','1','0']),('release',0,['0','9/4','9/2']),('switch',0,['0','1','2'])]:
            score,scene=canon.read_score(self.base/(name+'.json'))
            sol=canon.solve(score,scene)
            self.assertEqual((sol['free_relative_offsets'],[sol['entry_s'][x] for x in 'ABC']),(free,entries))

    def test_actual_shift_rejected(self):
        with self.assertRaisesRegex(ValueError,'1279 samples'):
            inspect(self.base/'middle.json',ROOT/'demo/middle',('C',ROOT/'demo/blind/C-shifted.wav'))

if __name__=='__main__':
    unittest.main()

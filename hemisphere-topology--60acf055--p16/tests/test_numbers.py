import json
from pathlib import Path
import subprocess
import sys
import unittest

CLI = Path(__file__).resolve().parents[1]/'hemisphere.py'


def audit(contents, kind):
    return subprocess.run([sys.executable,'-B',str(CLI),'-','--format',kind,'--require','manifold'],
                          input=contents,text=True,capture_output=True)


class CoordinateGrammar(unittest.TestCase):
    def test_obj_decimal_syntax(self):
        for op, record in [('v','1_0 0 0'), ('vt','１２'), ('vn','1 0 0x1')]:
            p = audit(f'{op} {record}\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n', 'obj')
            self.assertEqual(p.returncode,2,(op,p.stdout))
            self.assertIn('line 1',p.stderr)
        p = audit('v +.5 -0. 1E-42\nv +2e+900 1 0.0\nv 0 0 1\nf 1 2 3\n','obj')
        self.assertEqual(p.returncode,0,p.stderr)

    def test_json_finite_without_binary64_cast(self):
        for dim in (2,3,4):
            coords = [[10**400] + [0]*(dim-1), [0]*dim, [1]*dim]
            doc = json.dumps(dict(vertices=coords,faces=[[0,1,2]]))
            for raw in [doc,doc.replace(str(10**400),'1.25e400')]:
                p = audit(raw,'json')
                self.assertEqual(p.returncode,0,p.stderr)
        for raw in ['true','NaN','Infinity','"5"']:
            p = audit('{"vertices":[['+raw+',0]],"faces":[]}','json')
            self.assertEqual(p.returncode,2,p.stderr)

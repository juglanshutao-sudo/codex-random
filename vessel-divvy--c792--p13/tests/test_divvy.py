import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'divvy.py'
RING = ROOT / 'examples' / 'ring.json'


def invoke(*args, data=None):
    return subprocess.run([sys.executable, str(CLI), *map(str, args)], input=data,
                          text=True, capture_output=True, check=False)


class Workflow(unittest.TestCase):
    def test_ring_rotates_in_correct_direction(self):
        run = invoke('allocate', RING)
        self.assertEqual(run.returncode, 0, run.stderr)
        cert = json.loads(run.stdout)
        self.assertEqual(cert['allocation'], {'Ada': ['Barometer'], 'Bao': ['Sextant'], 'Cy': ['Compass']})
        self.assertEqual(cert['steps'][-1], {'action': 'rotate', 'cycle': ['Ada', 'Bao', 'Cy']})
        self.assertEqual(invoke('verify', RING, '-', data=run.stdout).returncode, 0)
        self.assertEqual(run.stdout, invoke('allocate', RING).stdout)

    def test_bad_certificate_rejected(self):
        run = invoke('allocate', RING)
        self.assertEqual(run.returncode, 0, run.stderr)
        good = json.loads(run.stdout)
        for mutation in (lambda c: c['steps'][-1]['cycle'].reverse(),
                         lambda c: c['steps'][0].update(to='Bao'),
                         lambda c: c['steps'].pop(),
                         lambda c: c['steps'][0]['sources'].pop(),
                         lambda c: c['allocation']['Cy'].append('Compass'),
                         lambda c: c['ef1'].pop(),
                         lambda c: c['ef1'][0].update(own='42'),
                         lambda c: c.update(input_sha256='0' * 64)):
            cert = copy.deepcopy(good)
            mutation(cert)
            result = invoke('verify', RING, '-', data=json.dumps(cert))
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_input_and_duplicate_keys(self):
        invalid = ['{}', '{"agents":["a"],"goods":[],"values":[[]],"values":[[]]}']
        for matrix in ([[-1]], [[True]], [[]], [[None]], [[{}]], [['1/0']]):
            invalid.append(json.dumps({'agents':['A'], 'goods':['g'], 'values':matrix}))
        for raw in invalid:
            run = invoke('allocate', '-', data=raw)
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertTrue(run.stderr)
            self.assertFalse(run.stdout)
            self.assertNotIn('Traceback', run.stderr)

    def test_fractions_no_goods_and_duplicate_agent(self):
        base = {'agents':['A','B'], 'goods':['only'], 'values':[['2/3'],[0.125]]}
        d = invoke('allocate','-',data=json.dumps(base))
        self.assertEqual(d.returncode, 0, d.stderr)
        cert = json.loads(d.stdout)
        self.assertIn({'observer':'B','holder':'A','own':'0','other':'1/8','remove':'only','after':'0'}, cert['ef1'])
        base.update(goods=[], values=[[],[]])
        d = invoke('allocate','-',data=json.dumps(base))
        self.assertEqual(d.returncode, 0, d.stderr)
        self.assertEqual(json.loads(d.stdout)['allocation'], {'A':[], 'B':[]})
        base.update(agents=['A','A'])
        self.assertEqual(invoke('allocate','-',data=json.dumps(base)).returncode, 2)

    def test_file_mode_keeps_existing_input(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            case = Path(tmp)/'case.json'
            case.write_bytes(RING.read_bytes())
            cert = Path(tmp)/'cert.json'
            self.assertEqual(invoke('allocate',case,'-o',cert).returncode, 0)
            self.assertEqual(invoke('verify',case,cert).returncode, 0)
            self.assertEqual(invoke('allocate',case,'-o',case).returncode, 2)
            self.assertEqual(case.read_bytes(), RING.read_bytes())


if __name__ == '__main__':
    unittest.main()

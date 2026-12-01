import copy
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from checker import verify
from ski import parse, display, run


class Lantern(unittest.TestCase):
    def test_rule_examples(self):
        for source, final in [('Ix','x'),('Kxy','x'),('Sxyz','xz(yz)'),('SKKz','z'),
                              ('Kx','Kx'),('Ixz','xz'),('f(Ix)','fx')]:
            p = run(parse(source))
            self.assertEqual(p['final'],parse(final))
            self.assertEqual(verify(p),{'kind':'normal-form'})

    def test_syntax(self):
        for s in ['', '(()','x()',')x','x22','xyz(','λx']:
            with self.assertRaises(ValueError):
                parse(s)
        for s in ['xyz', 'x(y(zk))','((SK)I)(x(Iz))','a'*2800]:
            self.assertEqual(parse(display(parse(s))),parse(s))

    def test_discarded_argument(self):
        src = parse('Ka(SII(SII))')
        p = run(src)
        self.assertEqual((p['moves'],p['final']),([['','K']],'a'))
        q = run(src,'applicative')
        self.assertEqual(verify(q),{'kind':'cycle','back_to':0})
        self.assertEqual(len(q['moves']),3)

    def test_boundaries(self):
        for s, k, n, outcome in [('I',0,1,'normal-form'),('Ix',0,3,'step-limit'),
                                 ('Ix',1,3,'normal-form'),('Sxy(abc)',1,11,'node-limit')]:
            p = run(parse(s),steps=k,nodes=n)
            self.assertEqual(verify(p)['kind'],outcome)
        with self.assertRaises(ValueError):
            run(parse('Ix'),nodes=2)

    def test_reject_change(self):
        p = run(parse('Ix(Iy)'))
        for key, val in [('strategy','applicative'),('moves',[['','I']]),
                         ('final','x'),('stop',{'kind':'step-limit'})]:
            q=copy.deepcopy(p)
            q[key]=val
            if key=='strategy':
                q=run(parse('Kx(Iy)'))
                q[key]=val
            with self.assertRaises(ValueError): verify(q)

    def test_independent_replay_corpus(self):
        rng = random.Random(423832)
        def source(n):
            if n==1: return rng.choice('SKIxyz')
            k=rng.randrange(1,n)
            return '('+source(k)+source(n-k)+')'
        for _ in range(400):
            s=parse(source(rng.randrange(1,24)))
            for strategy in ['normal','applicative']:
                verify(run(s,strategy,16,99))

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'proof.json'
            for cmd in [['trace','Sxyz','--certificate',str(path)],['check',str(path),'--replay']]:
                out=subprocess.run([sys.executable,'-B','lantern.py',*cmd],capture_output=True,text=True)
                self.assertEqual(out.returncode,0,out.stderr)
                self.assertIn('x z (y z)',out.stdout)

    def test_ambiguous_json_and_wrong_claim(self):
        import json
        proof = run(parse('Ka(SII(SII))'),'applicative')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'claim.json'
            good = json.dumps(proof)
            cases = [(good.replace('"strategy":', '"strategy":"normal","strategy":'), []),
                     (good.replace('"kind":', '"kind":"normal-form","kind":'), []),
                     (good, ['--expect','Ka(Ix)']),
                     (good.replace('"back_to": 0','"back_to": 1'), ['--replay'])]
            for data, flags in cases:
                path.write_text(data)
                result = subprocess.run([sys.executable,'-B','lantern.py','check',str(path),*flags],
                                        capture_output=True,text=True)
                self.assertEqual(result.returncode,2)
                self.assertEqual(result.stdout,'')
            path.write_text(good)
            result = subprocess.run([sys.executable,'-B','lantern.py','check',str(path),
                                     '--expect','K a ((S I I) (S I I))','--replay'],
                                    capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('Verified',result.stdout)

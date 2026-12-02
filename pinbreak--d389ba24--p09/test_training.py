import copy
import unittest
from drills import lessons
from engine import strips
from pinbreak import proof
from test_cli import run
from verify import verify


class CertificateTests(unittest.TestCase):
    def test_verify_real_and_counterfeit(self):
        for state in ("...", "XXX.XX", "X"*256):
            receipt = proof(state)
            self.assertEqual(verify(receipt),len(receipt["options"]))
        for key, bad in (("components",[]),("options",[]),("xor",True)):
            tampered = copy.deepcopy(proof("X"))
            tampered[key] = bad
            with self.assertRaises(ValueError):
                verify(tampered)

    def test_training(self):
        for seed in range(12):
            (_,_,a,_), (_,_,b,_), (_,_,c,_) = lessons(seed)
            hit = next(s+1 for s,n in strips(c) if n==4)
            keys = f"1 1\nhint\n{len(a)//2+1} 1\n{len(b)//2} 2\n{hit} 2\n"
            r = run("drill","--seed",seed,keys=keys)
            self.assertIn("完成 3/3，首次独立解出 2 题。",r.stdout)
            self.assertIn("对手能取",r.stdout)

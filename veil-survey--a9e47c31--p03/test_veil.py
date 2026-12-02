from fractions import Fraction as F
from itertools import product
import unittest

from veil import channel, outcomes, risk, ratio, ARMS


class SurveyChecks(unittest.TestCase):
    def test_protocol_channels(self):
        self.assertEqual(channel(3, "warner"), (F(1, 4), F(3, 4)))
        self.assertEqual(channel(3, "high-yes"), (F(5, 8), F(7, 8)))
        for r, arm in product([2, 3, 5], ARMS):
            self.assertEqual(ratio(*channel(r, arm)), r)

    def test_sequence_oracle(self):
        # Independently build every sequence using the participant-level mixture.
        for arm, p, c in product(ARMS, (F(0), F(1, 5), F(1)), (F(0), F(1, 4), F(1))):
            b, a = channel(3, arm)
            q = sum(w * (1-c) * cond for w, cond in [(p, a), (1-p, b)])
            errors = [F(0)] * 4
            for seq in product([0, 1], repeat=4):
                prob = F(1)
                for bit in seq:
                    prob *= q if bit else 1-q
                raw = (F(sum(seq), 4)-b)/(a-b)
                for offset, val in [(0, raw), (2, max(0, min(1, raw)))]:
                    errors[offset] += prob*(val-p)
                    errors[offset+1] += prob*(val-p)**2
            row = risk(3, 4, p, c, arm)
            for key, val in zip(('raw_bias','raw_mse','clip_bias','clip_mse'), errors):
                self.assertEqual(row[key], val)
            self.assertEqual(sum(w for _, w, _, _ in outcomes(4, p, c, b, a)), 1)

    def test_probe(self):
        self.assertEqual(risk(3, 1, F(1,5), F(0), 'low-yes')['clip_mse'], F(29,200))
        self.assertEqual(risk(3, 1, F(1,5), F(0), 'warner')['clip_mse'], F(1,4))

    def test_input_errors(self):
        for r, n, p, c in [(1,1,0,0),(2,0,0,0),(2,1,-1,0),(2,1,0,2)]:
            with self.assertRaises(ValueError):
                risk(r,n,F(p),F(c),'warner')

    def test_cli_diagnostics(self):
        import subprocess
        import sys
        for opt in ('--p', '--ratio', '--c'):
            run = subprocess.run([sys.executable,'-B','veil.py','case',opt,'1/0'],capture_output=True,text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn('expected a finite rational',run.stderr)
            self.assertNotIn('Traceback',run.stderr)
        run = subprocess.run([sys.executable,'-B','compare.py'],input='R,n,p,c,arm\n',
                             capture_output=True,text=True)
        self.assertNotEqual(run.returncode,0)
        self.assertIn('missing',run.stderr)
        self.assertNotIn('Traceback',run.stderr)

    def test_conditioning_from_labelled_coin_outcomes(self):
        from garbling import conditional_estimates, conditioned_risk
        for arm in ARMS[1:]:
            b,a = channel(2,arm)
            for y in range(5):
                bits = [1]*y+[0]*(4-y)
                expected = F(0)
                for coins in product((0,1),repeat=4):
                    if arm == 'low-yes':
                        count = sum(bit * coin for bit,coin in zip(bits,coins))
                    else:
                        count = sum(max(bit,coin) for bit,coin in zip(bits,coins))
                    estimate = (F(count,4)-b)/(a-b)
                    expected += max(F(0),min(F(1),estimate)) / 16
                self.assertEqual(conditional_estimates(2,4,arm)[y],expected)
            self.assertLess(conditioned_risk(2,4,F(1,2),arm),F(37,256))

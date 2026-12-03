import math
import unittest
from orbit import run


class OrbitTests(unittest.TestCase):
    def test_grid(self):
        for base in range(2, 17):
            data = [dict(base=base, num=n, den=q)
                    for q in range(1, 76) for n in range(-3, 4)]
            report = run(data, 'shared')
            self.assertEqual(report['agreements'], len(data))
            for r in report['rows']:
                a, q = r['reduced']
                t, d = r['prefix'], r['period']
                w = r['certificate']
                m = w['m']
                self.assertEqual(q // math.gcd(q, base**t), m)
                if t:
                    self.assertNotEqual(q // math.gcd(q, base**(t-1)), m)
                self.assertEqual(abs(a)*pow(base, t+d, q) % q, w['entry'])
                if d:
                    factors = [p for p in range(2, d+1) if d % p == 0 and
                               all(p % k for k in range(2, math.isqrt(p)+1))]
                    self.assertEqual(w['proper_powers'], [[p, pow(base, d//p, m)] for p in factors])

    def test_reference_examples(self):
        for base, den, expected in [(3,7,6), (4,7,3), (4,5,2), (6,5,1), (5,41,20)]:
            self.assertEqual(run([dict(base=base, num=1, den=den)], 'none')['rows'][0]['period'], expected)

    def test_sign_and_improper(self):
        row = run([dict(base=12, num=50, den=-24)], 'shared')['rows'][0]
        self.assertEqual((row['reduced'], row['prefix'], row['period']), ([-25,12], 1,0))

    def test_halving_accounting(self):
        queries = [dict(base=10, num=1, den=23)] * 2
        for policy in ("shared", "none"):
            unit, halves = (run(queries, policy, model) for model in ("unit", "halvings"))
            for i in range(2):
                before, after = unit['rows'][i], halves['rows'][i]
                expected = 6 if i == 0 or policy == "none" else 0
                self.assertEqual(after["cost"]["order"].get("exponent_halvings", 0), expected)
                self.assertEqual(after['certificate'], before['certificate'])
                self.assertEqual(after["cost"]["walk"], before["cost"]["walk"])
                self.assertGreater(after["audit_cost"]["exponent_halvings"], 0)
            self.assertEqual(unit["first_query"]["order"] - unit["first_query"]["walk"], -4)
            self.assertEqual(halves["first_query"]["order"] - halves["first_query"]["walk"], 2)

    def test_bad_inputs(self):
        for q in ({'base': 2, 'num': True, 'den': 1}, {'base': 2, 'num': 1, 'den': 0}, {}, None):
            with self.assertRaises(ValueError):
                run([q], 'none')


if __name__ == '__main__':
    unittest.main()

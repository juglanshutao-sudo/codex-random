import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ExactLimits(unittest.TestCase):
    def run_cli(self, args, data):
        return subprocess.run([sys.executable, str(ROOT/'divvy.py'), *args],
                              text=True, input=data, capture_output=True)

    def test_raw_number_limit_precedes_normalization(self):
        template = '{"agents":["A"],"goods":["x"],"values":[[%s]]}'
        for raw in ('1e' + '0'*305, '0.'+'0'*305+'e305', '1'*301):
            with self.subTest(raw=raw):
                r = self.run_cli(['allocate','-'],template % raw)
                self.assertEqual(r.returncode,2)
                self.assertIn('300-character',r.stderr)

    def test_exact_large_total_roundtrips_independent_decimal_parser(self):
        import tempfile
        from fractions import Fraction
        row = ['1/'+str(10**275 + 2*i + 1) for i in range(45)]
        case = json.dumps(dict(agents=['A','B'], goods=list(map(str,range(45))), values=[row,row]))
        run = self.run_cli(['allocate','-'],case)
        self.assertEqual(run.returncode,0,run.stderr)
        cert = json.loads(run.stdout)
        own = cert['ef1'][0]['own']
        self.assertGreater(len(own.split('/')[1]),4300)
        # Decimal strings can be parsed without CPython's integer-string digit limit.
        from decimal import Decimal
        num,den = own.split('/')
        observed = Fraction(int(Decimal(num)),int(Decimal(den)))
        expected = sum(Fraction(row[int(g)]) for g in cert['allocation']['A'])
        self.assertEqual(observed,expected)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            fixture = Path(tmp)/'case.json'
            fixture.write_text(case)
            check = self.run_cli(['verify',str(fixture),'-'],run.stdout)
            self.assertEqual(check.returncode,0,check.stderr)

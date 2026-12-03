"""Exercise the file parser and exact compatibility check using raw JSON lexemes."""
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from loop_head import main, read
from hydraulics import solve


def chain(demands):
    nodes = ','.join('{"id":"n%d","demand":%s}' % (i,v) for i,v in enumerate(demands))
    edges = ','.join('{"id":"p%d","from":"n%d","to":"n%d","r":1}' % (i,i,i+1)
                     for i in range(len(demands)-1))
    return '{"nodes":[' + nodes + '],"edges":[' + edges + ']}'


class DecimalInput(unittest.TestCase):
    def test_exact_compatibility(self):
        rows = [
            (['0.10000000000000001','0.20000000000000002','-0.30000000000000003'], 'relative'),
            (['0.10000000000000001','-0.1'], 'infeasible'),
            (['0e-999999999'], 'relative'),
            (['1.0000000000000001e-323','-1e-323'], 'infeasible')
        ]
        with tempfile.TemporaryDirectory() as t:
            path = Path(t)/'input.json'
            for dd, expected in rows:
                with self.subTest(dd=dd):
                    path.write_text(chain(dd))
                    c = solve(read(path))['components'][0]
                    self.assertEqual(c['status'], expected)
            self.assertEqual(c['total_demand_exact_L_s'], '1E-339')

    def test_invalid_exponents_and_special_values(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t)/'input.json'
            for token in ['1e-999999999', '1e999999999', '1e-'+'9'*49,
                          '1e-'+'9'*1100, 'NaN', 'Infinity', '100000000.0000000001']:
                with self.subTest(token=token), redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                    path.write_text(chain([token]))
                    self.assertEqual(main([str(path)]), 1)

    def test_exact_resistance_lower_bound(self):
        with tempfile.TemporaryDirectory() as t, redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            path = Path(t)/'input.json'
            path.write_text(chain(['0','0']).replace('"r":1', '"r":0.0000000099999999999999999'))
            self.assertEqual(main([str(path)]), 1)

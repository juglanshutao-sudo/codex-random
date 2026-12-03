"""CLI-level conflict regressions. Run this module directly to capture raw outcomes."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).parent
FIXTURE = (ROOT / 'examples/check.ang').read_text()
CONFLICTS = [
    ('SYMMETRY', '# Symmetry 22', '# Symmetry 43', 3),
    ('GRID', '# GRID: HexGrid', '# GRID: SqrGrid', 7),
    ('XSTEP', '# XSTEP: 2', '# XSTEP: 1', 8),
]


def exercise():
    for key, first, second, lineno in CONFLICTS:
        with TemporaryDirectory(dir=ROOT) as temp:
            source, out = Path(temp)/'bad.ang', Path(temp)/'output'
            source.write_text(FIXTURE.replace(second, first+'\n'+second, 1))
            result = subprocess.run([sys.executable,'-B',str(ROOT/'kam.py'),'map',str(source),
                                     '--out',str(out)], capture_output=True, text=True)
            yield key, lineno, result.returncode, result.stderr.strip(), out.exists()


class HeaderTests(unittest.TestCase):
    def test_conflicts(self):
        for key, lineno, code, error, output_created in exercise():
            with self.subTest(key):
                self.assertEqual(code, 2)
                self.assertIn(key, error)
                self.assertIn(f'line {lineno}', error)
                self.assertIn(f'line {lineno+1}', error)
                self.assertFalse(output_created)

    def test_equivalent_headers_and_phase_scope(self):
        from kam import read_ang
        with TemporaryDirectory(dir=ROOT) as temp:
            source = Path(temp)/'ok.ang'
            source.write_text(FIXTURE.replace('# XSTEP: 1','# XSTEP: 1.0\n# XSTEP: 1'))
            scan = read_ang(source)
            self.assertEqual(scan.phases[1]['MATERIALNAME'],'Synthetic_A')
            self.assertEqual(scan.phases[2]['MATERIALNAME'],'Synthetic_B')


if __name__ == '__main__':
    for key, line, code, error, exists in exercise():
        print(f'{key} lines {line}/{line+1}; exit={code}; output_created={exists}; stderr={error!r}')

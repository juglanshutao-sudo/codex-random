import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AuditExit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)/'data'
        shutil.copytree(ROOT/'data', self.data)

    def run_cli(self):
        return subprocess.run([sys.executable, '-B', str(ROOT/'audit_examples.py'), '--data', str(self.data)],
                              text=True, capture_output=True)

    def test_reference_mutation(self):
        ref = self.data/'pmagpy/di_tilt.out'
        ref.write_text(ref.read_text().replace('37.5', '47.5', 1))
        p = self.run_cli()
        self.assertEqual(p.returncode, 1)
        self.assertIn('79', p.stdout)
        self.assertIn('di_tilt.out:1 row-001', p.stderr)

    def test_known_flag_wrong_magnitude(self):
        ref = self.data/'jan_mayen/published.csv'
        ref.write_text(ref.read_text().replace('jm021,8,27.8','jm021,8,39.8'))
        p = self.run_cli()
        self.assertEqual(p.returncode, 1)
        self.assertIn('jm021 已登记的球面差异改变', p.stderr)

    def test_flagged_reference_r_changes(self):
        ref = self.data/'jan_mayen/published.csv'
        ref.write_text(ref.read_text().replace('7.9825', '7.9625'))
        p = self.run_cli()
        self.assertEqual(p.returncode, 1)
        self.assertIn('jm009 参考列 dir_r', p.stderr)

    def test_missing_site(self):
        ref = self.data/'jan_mayen/published.csv'
        ref.write_text('\n'.join(ref.read_text().splitlines()[:-1])+'\n')
        self.assertEqual(self.run_cli().returncode, 1)

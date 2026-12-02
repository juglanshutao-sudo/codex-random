from pathlib import Path
import subprocess
import sys
import unittest


class ArchiveTests(unittest.TestCase):
    def test_published_cases_through_cli(self):
        replay = Path(__file__).resolve().parents[1] / 'examples/archive/replay.py'
        run = subprocess.run([sys.executable, '-B', str(replay)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('8 archive cases matched; 3 named suggestions', run.stdout)

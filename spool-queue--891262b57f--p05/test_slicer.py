import json
from pathlib import Path
import subprocess
import sys
import unittest

from spool_plan import slicer_grams, PlanError


class SlicerTests(unittest.TestCase):
    def test_conservative_intake(self):
        for raw, expected in [('6.47', 65), ('6.40', 64), ('0.000001', 1), ('100', 1000)]:
            self.assertEqual(slicer_grams(raw), expected)
        for raw in ['-1', '1e5', '0.1234567', '']:
            with self.assertRaises(PlanError):
                slicer_grams(raw)

    def test_published_weight_uses_second_spool(self):
        base = Path(__file__).resolve().parent
        args = [sys.executable, '-B', base/'spool_plan.py', base/'examples/modeled-spools.csv',
                base/'examples/slicer-jobs.csv']
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
        run = subprocess.run(args + ['--slicer-precision'], capture_output=True, check=True)
        plan = json.loads(run.stdout)
        self.assertEqual(plan['assignments'][0]['spool'], 'B')
        self.assertEqual(plan['slicer_intake'], [dict(job='issue13915', estimate_g='6.47', planned_g='6.5')])
        self.assertEqual(plan['spools'][1]['remaining_g'], '1.0')

import json
from pathlib import Path
import tempfile
import unittest

from coverage_bounds import bounds
from study import run, audit


class ReplayTest(unittest.TestCase):
    def test_seed_and_intervals(self):
        with tempfile.TemporaryDirectory() as name:
            dest = Path(name)/"sample"
            run(dest, [.5], [8], 12, 42)
            self.assertEqual(audit(dest, replay=True), 12)
            settings = dest/"design.json"
            config = json.loads(settings.read_text())
            config["seed"] = 43
            settings.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, "seed replay disagrees"):
                audit(dest, replay=True)
        lo, hi, cap = bounds(.01, 2, 160, 0)
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertAlmostEqual(cap, 1-1/1.01**2)

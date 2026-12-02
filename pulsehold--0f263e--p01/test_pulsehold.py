import contextlib
import csv
import io
import itertools
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from pulsehold import Controller, Pulse, Signal, cutoff_grid, generate, ledger, study


class PulseTests(unittest.TestCase):
    def setUp(self):
        self.s = Signal(60, "steady", 8, 12, 6)
        self.model = Controller(600, 120, [Pulse(0, 0, self.s, 60)])

    def test_manual(self):
        held = ledger(self.s, 60, 60, 600)
        self.assertEqual((held.transfer, held.ride, held.downstream, held.missed), (0, 12, 6, 0))
        self.assertEqual(ledger(self.s, 60, 0, 600).total, 72)
        self.assertEqual(ledger(self.s, 61, 60, 600).missed, 8)
        self.assertEqual(ledger(self.s, -15, 120, 600).transfer, 2)
        self.assertEqual(ledger(self.s, -15, 120, 600).hold, 0)

    def test_headway_triangles(self):
        for d in (0, 1, 15, 120):
            base = 2 * 600**2 / 2
            extra = ((600 + d)**2 + (600 - d)**2) / 2 - base
            self.assertAlmostEqual(extra * 6 / 3600, ledger(self.s, d, d, 600).downstream)

    def test_oracle_matches_exhaustive_enumeration(self):
        for eta, transfers, onboard in itertools.product(range(-15, 181, 7), (0, 1, 8), (0, 12, 100)):
            s = Signal(eta, "steady", transfers, onboard, 6)
            chosen = self.model.action("oracle", Pulse(0, 0, s, eta))
            self.assertEqual(ledger(s, eta, chosen, 600).total,
                             min(ledger(s, eta, c, 600).total for c in self.model.grid))

    def test_no_future_information(self):
        for rule in ("depart", "fixed", "point", "adjusted", "distribution"):
            caps = {self.model.action(rule, Pulse(0, 0, self.s, t)) for t in (1, 59, 90, 121)}
            self.assertEqual(len(caps), 1)

    def test_boundaries(self):
        self.assertEqual(cutoff_grid(22), (0, 15, 22))
        self.assertEqual(cutoff_grid(0), (0,))
        days = generate("fixed", 2, 100, 50, 1)
        self.assertTrue(all(-100 < p.arrival < 100 for p in days))

    def test_cli_experiment_zero_budget(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            args = Namespace(command="study", seed=1, headway=420, max_hold=0, error_scale=0.5,
                             load_scale=2, shift=-10, out=Path(tmp))
            study(args)
            with (args.out / "summary.csv").open() as f:
                self.assertTrue(all(float(r["delta"]) == 0 for r in csv.DictReader(f)))


if __name__ == "__main__":
    unittest.main()

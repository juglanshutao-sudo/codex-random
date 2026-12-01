import math
import unittest
from thermostat import Config, benchmark, oracle, simulate


class ThermostatTests(unittest.TestCase):
    def test_analytic_cycle(self):
        cfg = Config()
        warm, cool = 14400 * math.log(15 / 13), 14400 * math.log(13 / 11)
        reference = oracle(cfg, warm + cool + 100)
        self.assertEqual(len(reference.events), 2)
        self.assertAlmostEqual(reference.events[0], warm)
        self.assertAlmostEqual(reference.energy_kwh, 2.6 * (warm + 100) / 3600)

    def test_many_events_inside_one_step(self):
        result = simulate(Config(), 86400, 86400, "split")
        reference = oracle(Config(), 86400)
        self.assertEqual(len(result.events), len(reference.events))
        self.assertGreater(len(result.events), 30)
        self.assertLess(max(abs(e.time_s-t) for e, t in zip(result.events, reference.events)), 1e-5)
        self.assertLess(abs(result.energy_kwh-reference.energy_kwh), 1e-8)

    def test_no_event_controls(self):
        for cfg, horizon in [(Config(), 123), (Config(hot=20), 86400)]:
            for method in ["split", "endpoint"]:
                run = simulate(cfg, horizon, 7200, method)
                self.assertEqual(run.events, [])
                self.assertAlmostEqual(run.energy_kwh, cfg.power*horizon/3600)

    def test_registered_grid(self):
        rows, _ = benchmark(Config(), 86400, [15, 60, 300, 900, 3600, 7200])
        self.assertEqual(len(rows), 12)
        for row in rows:
            if row["method"] == "split":
                self.assertEqual(row["unmatched_events"], 0)
                self.assertLess(row["max_event_error_s"], 1e-5)
                self.assertLess(abs(row["energy_bias_kwh"]), 1e-8)

    def test_trailing_partial_step(self):
        for mode in ["endpoint", "split"]:
            run = simulate(Config(), 86401, 900, mode)
            on = True
            last = on_time = 0
            for event in run.events:
                if on:
                    on_time += event.time_s - last
                on = not on
                last = event.time_s
            if on:
                on_time += 86401-last
            self.assertAlmostEqual(run.energy_kwh, on_time*Config().power/3600)

import unittest
from random import Random
from math import gcd

from gauge import PaneSampler, quantiles
from resonance import indices, window_sample, STRIDE


class PhaseMechanism(unittest.TestCase):
    def test_fixed_sampler_equivalence_for_every_phase(self):
        selected_seeds = {}
        for seed in range(1000):
            selected_seeds.setdefault(Random(seed).randrange(16), seed)
        self.assertEqual(len(selected_seeds), 16)
        for phase, seed in selected_seeds.items():
            data = [(i + 5) % 31 for i in range(1025)]
            sampler = PaneSampler('periodic', 128, 8, 1024, seed)
            schedule = indices(phase, [0] * 65)
            for end, x in enumerate(data, 1):
                sampler.add(x)
                if end in (320, 513, 1025):
                    for width in (193, end-1):
                        from_sampler = sorted(v for v,w in sampler.active(width))
                        from_schedule = window_sample(data, schedule, end, width)
                        self.assertEqual(from_sampler, from_schedule)

    def test_disabled_reset_gives_identical_scores(self):
        values = [(i+2) % 17 for i in range(256)]
        fixed = indices(4, [0] * 16)
        reset = indices(4, [16] * 16)
        for width in (193, 255):
            a = window_sample(values, fixed, 255, width)
            b = window_sample(values, reset, 255, width)
            self.assertEqual(quantiles([(v,1) for v in a], [50,90,99]),
                             quantiles([(v,1) for v in b], [50,90,99]))

    def test_closed_form_coverage(self):
        for period in (15, 16, 17, 30, 32, 48, 64):
            values = [i % period for i in range(2048)]
            for phase in range(16):
                selected = window_sample(values, indices(phase, [0]*128), 2048, 2048)
                self.assertEqual(len(set(selected)), period // gcd(period, STRIDE))

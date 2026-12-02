import itertools
import unittest
from rankribbon import Medoid, Reservoir
from envelopes import worst_witness


class EnvelopeTests(unittest.TestCase):
    def test_all_ranks_against_direct_queries(self):
        attempts = 0
        for sequence in itertools.product((1, 3, 10), repeat=5):
            ordered = sorted(sequence)
            for capacity in (1, 2, 3, 5):
                for sketch in (Medoid(capacity), Reservoir(capacity, 97)):
                    for value in sequence:
                        sketch.add(value)
                    direct = []
                    for rank in range(1, 6):
                        estimate = sketch.quantile(rank, 5)
                        matching = [i for i,v in enumerate(ordered, 1) if estimate == v]
                        direct.append((min(abs(i-rank) for i in matching), rank, estimate, min(matching), max(matching)))
                    self.assertEqual(worst_witness(sketch, ordered), max(direct, key=lambda w: w[0]))
                    attempts += 1
        self.assertEqual(attempts, 1944)

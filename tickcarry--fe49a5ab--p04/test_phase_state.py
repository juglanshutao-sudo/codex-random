from fractions import Fraction
import unittest
from tickcarry import Phase

class PhaseState(unittest.TestCase):
    def test_aligned_packets_discard_old_denominators(self):
        phase = Phase()
        for denominator in (7, 11, 13, 17, 19, 23, 29, 31):
            phase.set_rate(Fraction(1, denominator))
            self.assertEqual(sum(phase.advance() for _ in range(denominator)), 1)
        phase.set_rate(Fraction(1))
        self.assertEqual((phase.numerator,phase.denominator),(1,2))

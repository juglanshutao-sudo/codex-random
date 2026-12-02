import unittest
from fractions import Fraction as F

from renewal import LAWS, Law
from startup import MOMENTS, ordinary_control, stationary_control


def countdown_oracle(law, window, initial):
    """Tickwise countdown Markov chain independent of the production interval recurrence."""
    p = {l: F(w, sum(law.weights)) for l, w in zip(law.lengths, law.weights)}
    mass = [F(0)] * (max(p) + 1)
    for length, prob in p.items():
        if initial == "ordinary":
            mass[length] += prob
        else:
            for residual in range(1, length + 1):
                mass[residual] += prob / sum(l * v for l, v in p.items())
    sums = [F(0)] * 5
    for tick in range(window):
        assert sum(mass) == 1
        for r, prob in enumerate(mass):
            recorded = min(r, window - tick)
            for j, val in enumerate((r, recorded, r > recorded, r * r, recorded * recorded)):
                sums[j] += val * prob
        next_mass = mass[1:] + [F(0)]
        next_mass[0] = F(0)
        for length, prob in p.items():
            next_mass[length] += mass[1] * prob
        mass = next_mass
    return dict(zip(MOMENTS, (v / window for v in sums)))


class StartupTests(unittest.TestCase):
    def test_independent_countdown_chain(self):
        for law in [*LAWS[:2], Law("custom", (2, 5, 7), (4, 2, 1))]:
            for window in (1, 2, 3, 8, 16):
                for initial, solver in (("ordinary", ordinary_control), ("stationary", stationary_control)):
                    self.assertEqual(solver(law, window), countdown_oracle(law, window, initial))

    def test_opening_and_closing_align(self):
        for window in (4, 16, 64):
            result = ordinary_control(LAWS[0], window)
            self.assertEqual(result["censored"], 0)
            self.assertEqual(result["recorded_wait"], F(5, 2))

    def test_opening_in_one_tick_window(self):
        for law in LAWS:
            result = ordinary_control(law, 1)
            self.assertEqual(result["full_wait"], F(law.time_cdf[-1], law.event_cdf[-1]))
            self.assertEqual(result["recorded_wait"], 1)

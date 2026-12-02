"""V0 exhaustive check of causal cutoff, tie stability and conservation."""
from fractions import Fraction
from itertools import product
from model import Event, Weir


def verify():
    count = 0
    for keys in product((-1, 0, 2), repeat=5):
        for fixed in (0, 1, None):
            weir = Weir(fixed, window=3, q=Fraction(2, 3))
            main, late = [], []
            high = None
            w = None
            history = []
            for i, t in enumerate(keys, 1):
                trace, output = weir.push(Event(t, i))
                expected_late = w is not None and t < w
                assert trace["late"] == expected_late
                if expected_late:
                    late.append(i)
                high = max(keys[:i])
                history.append(high-t)
                # Explicit percentile via minimum value reaching empirical CDF >= 2/3.
                recent = history[-3:]
                lag = fixed if fixed is not None else min(
                    x for x in recent if 3*sum(v <= x for v in recent) >= 2*len(recent))
                w = high-lag if w is None else max(w, high-lag)
                assert trace["frontier"] == w
                main.extend((time, seq) for time, seq, _ in output)
            main.extend((time, seq) for time, seq, _ in weir.finish())
            assert main == sorted((t, i) for i, t in enumerate(keys, 1) if i not in late)
            count += 1
    print(f"{count} exhaustive stream/policy pairs passed")


if __name__ == "__main__":
    verify()

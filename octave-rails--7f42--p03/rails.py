"""Frequency-domain calculations for octave tuning in the pinned-string model."""
import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Pair:
    k: int
    low_hz: float
    upper_hz: float  # before multiplying the whole upper spectrum by the tuning ratio
    weight: float


ORDERS = tuple(range(1, 7))
ODD = (1, 3, 5)
EVEN = (2, 4, 6)


def partial(fundamental, order, stiffness):
    return fundamental * order * math.sqrt((1 + stiffness * order**2) / (1 + stiffness))


def make_pairs(low, b_low, b_upper, decay):
    if not all(math.isfinite(x) for x in (low, b_low, b_upper, decay)):
        raise ValueError("parameters must be finite")
    if not 20 <= low <= 2000 or not all(0 <= b <= .1 for b in (b_low, b_upper)):
        raise ValueError("use a 20–2000 Hz lower tone and stiffness between 0 and 0.1")
    if not 0 <= decay <= 6:
        raise ValueError("amplitude decay must be between 0 and 6")
    return [Pair(k, partial(low, 2*k, b_low), partial(2*low, k, b_upper),
                 (2*k)**(-decay) * k**(-decay)) for k in ORDERS]


def observe(pairs, seed, sigma_cents):
    rng = random.Random(seed)

    def jitter(value):
        return value * 2**(rng.gauss(0, sigma_cents)/1200)

    return [Pair(p.k, jitter(p.low_hz), jitter(p.upper_hz), p.weight) for p in pairs]


def tune(pairs, training):
    # s multiplies the complete upper-note spectrum. Its reference fundamental is 2*low.
    first = next(p for p in pairs if p.k == 1)
    fit = [p for p in pairs if p.k in training]
    s = sum(p.weight * p.low_hz * p.upper_hz for p in fit) / sum(
        p.weight * p.upper_hz**2 for p in fit)
    return {"tet": 1., "first": first.low_hz / first.upper_hz, "multi": s}


def score(pairs, scale, orders):
    group = [p for p in pairs if p.k in orders]
    return math.sqrt(sum(p.weight * (p.low_hz - scale*p.upper_hz)**2 for p in group)
                     / sum(p.weight for p in group))


def readout(pairs, scale, train, test):
    return {"cents": 1200 * math.log2(scale), "train_hz": score(pairs, scale, train),
            "held_hz": score(pairs, scale, test), "first_hz": score(pairs, scale, (1,)),
            "all_hz": score(pairs, scale, ORDERS)}

"""Discrete equilibrium renewal paths and observation at a finite-window tick."""
from bisect import bisect_right
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import accumulate


@dataclass(frozen=True)
class Law:
    name: str
    lengths: tuple[int, ...]
    weights: tuple[int, ...]
    event_cdf: tuple[int, ...] = field(init=False, repr=False)
    time_cdf: tuple[int, ...] = field(init=False, repr=False)

    def __post_init__(self):
        if not self.lengths or len(self.lengths) != len(self.weights):
            raise ValueError("one event weight per possible length required")
        if any(type(x) is not int or x <= 0 for x in self.lengths + self.weights):
            raise ValueError("lengths and weights must be positive integers")
        if sorted(set(self.lengths)) != list(self.lengths):
            raise ValueError("lengths must be strictly increasing")
        object.__setattr__(self, "event_cdf", tuple(accumulate(self.weights)))
        time_weights = (l * w for l, w in zip(self.lengths, self.weights))
        object.__setattr__(self, "time_cdf", tuple(accumulate(time_weights)))

    def draw(self, rng, *, stationary=False):
        cdf = self.time_cdf if stationary else self.event_cdf
        return self.lengths[bisect_right(cdf, rng.randrange(cdf[-1]))]


LAWS = (
    Law("constant", (4,), (1,)),
    Law("two_point", (1, 16), (15, 1)),
    Law("capped_power", (1, 4, 16, 64, 256), (4096, 512, 64, 8, 1)),
)
WINDOWS = (16, 64, 256)
MEASURES = ("ordinary_gap", "inspected_gap", "full_wait", "recorded_wait", "censored")


def exact(law, window):
    """Sum over stationary positions and uniformly many possible closing horizons."""
    if window < 1:
        raise ValueError("window must be positive")
    positions = law.time_cdf[-1]
    gap_sum = full_sum = square_sum = clipped_sum = censored_sum = 0
    for length, weight in zip(law.lengths, law.weights):
        gap_sum += length * length * weight
        for wait in range(1, length + 1):
            full_sum += wait * weight
            square_sum += wait * wait * weight
            # Among remaining-horizon values 1..window, these truncate the wait.
            k = min(window, wait - 1)
            censored_sum += k * weight
            clipped_sum += (k * (k + 1) // 2 + (window - k) * wait) * weight
    mean = Fraction(full_sum, positions)
    return {
        "ordinary_gap": Fraction(positions, law.event_cdf[-1]),
        "inspected_gap": Fraction(gap_sum, positions),
        "full_wait": mean,
        "recorded_wait": Fraction(clipped_sum, positions * window),
        "censored": Fraction(censored_sum, positions * window),
        "full_variance": Fraction(square_sum, positions) - mean ** 2,
    }


def inspect_path(law, window, rng, *, initial="stationary"):
    """Initialize at equilibrium or an ordinary event, then renew up to inspection."""
    if initial not in ("ordinary", "stationary"):
        raise ValueError("initial must be ordinary or stationary")
    tick = rng.randrange(window)
    length = law.draw(rng, stationary=(initial == "stationary"))
    start = -rng.randrange(length) if initial == "stationary" else 0
    while start + length <= tick:
        start += length
        length = law.draw(rng)
    full_wait = start + length - tick
    remaining = window - tick
    return {
        "tick": tick,
        "cycle_start": start,
        "ordinary_gap": law.draw(rng),
        "inspected_gap": length,
        "full_wait": full_wait,
        "recorded_wait": min(remaining, full_wait),
        "censored": int(full_wait > remaining),
    }

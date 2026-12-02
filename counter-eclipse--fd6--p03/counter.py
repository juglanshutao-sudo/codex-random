"""Event-driven stationary counter and mean-response inversions."""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import math
import random


def seed_for(*parts):
    label = "|".join(map(str, parts)).encode("ascii")
    return int.from_bytes(hashlib.sha256(label).digest()[:8], "big")


def finite(value, label, *, zero=False):
    if not math.isfinite(value) or (value < 0 if zero else value <= 0):
        raise ValueError(f"{label} must be finite and {'nonnegative' if zero else 'positive'}")
    return value


def transmission(value):
    if not 0 < value < 1:
        raise ValueError("filter transmission must be strictly between 0 and 1")
    return value


def model_check(model):
    if model not in ("prolongable", "nonprolongable"):
        raise ValueError("unknown counter model")


def transition(time, ready, tau, model):
    accepted = time >= ready
    return accepted, (time + tau if accepted or model == "prolongable" else ready)


def exposure(rate, tau, duration, prefix, model, seed, record=None):
    """Return full and prefix counts. Both windows include 0 and exclude their end.

    record(time, phase, event, ready_after) can receive a replay. An anchor's
    prior acceptance is immaterial for the prolongable process.
    """
    finite(rate, "rate", zero=True)
    finite(tau, "dead time", zero=True)
    finite(duration, "duration")
    model_check(model)
    if not 0 <= prefix <= duration:
        raise ValueError("prefix must be within the exposure")
    if rate == 0:
        return 0, 0
    rng = random.Random(seed)
    if model == "prolongable":
        anchor = -rng.expovariate(rate)
        ready = anchor + tau
        if record:
            record(anchor, "history", "last_arrival", ready)
    else:
        # Renewal cycle = deterministic busy spell + exponential idle spell.
        # Conditional age in a busy spell is uniform; in idle it is exponential.
        idle_probability = 1 / (1 + rate * tau)
        idle = rng.random() < idle_probability
        anchor = -tau - rng.expovariate(rate) if idle else -rng.random() * tau
        ready = anchor + tau
        if record:
            record(anchor, "history", "last_accepted", ready)
            # A separate RNG keeps forward outcomes identical with/without trace.
            history = random.Random(seed_for(seed, "history"))
            lost = anchor + history.expovariate(rate)
            while lost < min(0, ready):
                record(lost, "history", "lost", ready)
                lost += history.expovariate(rate)
    total = first = 0
    time = rng.expovariate(rate)
    while time < duration:
        accepted, ready = transition(time, ready, tau, model)
        if accepted:
            total += 1
            first += time < prefix
        if record:
            record(time, "exposure", "counted" if accepted else "lost", ready)
        time += rng.expovariate(rate)
    return total, first


def roots(y):
    """All positive roots of x exp(-x)=y, with binary64 peak treated explicitly."""
    if y <= 0 or y > math.exp(-1):
        return ()
    if y == math.exp(-1):
        return (1.0,)
    log_y = math.log(y)
    def solve(lo, hi, increasing):
        for _ in range(70):
            mid = (lo + hi) * .5
            below = math.log(mid) - mid < log_y
            if below == increasing:
                lo = mid
            else:
                hi = mid
        return (lo + hi) * .5
    high_end = 2
    while math.log(high_end) - high_end > log_y:
        high_end *= 2
    return solve(0., min(1., math.e * y), True), solve(1., high_end, False)


@dataclass(frozen=True)
class Estimate:
    status: str
    rate: float | None = None
    solutions: tuple = ()


def single(count, duration, tau=1., a=1.):
    finite(duration, "duration")
    finite(tau, "dead time", zero=True)
    if count < 0 or not isinstance(count, int):
        raise ValueError("count must be a nonnegative integer")
    if not 0 < a <= 1:
        raise ValueError("transmission must be in (0,1]")
    duration, a = float(duration), float(a)
    if count == 0:
        return Estimate("zero_count")
    if tau == 0:
        rate = count / duration / a
        return Estimate("ok", rate, (rate,))
    candidates = tuple(x / tau / a for x in roots(count / duration * tau))
    return Estimate("ok", candidates[0], candidates) if candidates else Estimate("above_peak")


def dual(open_count, open_time, filtered_count, filtered_time, tau=1., a=.35):
    finite(open_time, "open duration")
    finite(filtered_time, "filtered duration")
    finite(tau, "dead time", zero=True)
    transmission(a)
    for count in (open_count, filtered_count):
        if count < 0 or not isinstance(count, int):
            raise ValueError("counts must be nonnegative integers")
    # Decimal CLI tokens and the shortest decimal repr of API floats specify
    # physical inputs. Integer cross-products preserve exact count-ratio ties.
    t_open = Fraction(str(open_time))
    t_filtered = Fraction(str(filtered_time))
    transmission_fraction = Fraction(str(a))
    if tau == 0:
        # No loss. MLE under independent Poisson exposure with known attenuation.
        total = open_count + filtered_count
        if total == 0:
            return Estimate("zero_both")
        return Estimate("ok", float(total / (t_open + transmission_fraction * t_filtered)))
    if open_count == 0 or filtered_count == 0:
        status = "zero_both" if open_count == filtered_count else ("zero_open" if not open_count else "zero_filtered")
        return Estimate(status)
    ratio = filtered_count * t_open / (open_count * t_filtered * transmission_fraction)
    excess = ratio.numerator - ratio.denominator
    if excess <= 0:
        return Estimate("nonpositive")
    if excess <= ratio.denominator:
        log_ratio = math.log1p(excess / ratio.denominator)
    else:
        try:
            log_ratio = math.log(float(ratio))
        except OverflowError:
            log_ratio = math.log(ratio.numerator) - math.log(ratio.denominator)
    scale = float(1 - transmission_fraction) * tau
    if scale == 0:
        return Estimate("out_of_range")
    rate = log_ratio / scale
    return Estimate("ok", rate) if 0 < rate < math.inf else Estimate("out_of_range")


def branch(rate, tau=1.):
    product = rate * tau
    return "low" if product < 1 else ("high" if product > 1 else "crest")

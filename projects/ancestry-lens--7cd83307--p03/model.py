"""Binary HMM with an exact filter and a paired bootstrap particle filter."""
import hashlib
import math
import random
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate


def stream(seed, label):
    """Derive independent, reproducible purposes without Python's salted hash."""
    key = hashlib.sha256(f"ancestry-lens/1/{seed}/{label}".encode()).digest()
    return random.Random(int.from_bytes(key, "big"))


def probability(value, label, endpoints=True):
    if type(value) not in (float, int) or (type(value) is float and not math.isfinite(value)):
        raise ValueError(f"{label} must be a finite number")
    if not (0 <= value <= 1 if endpoints else 0 < value < 1):
        bounds = "[0, 1]" if endpoints else "(0, 1)"
        raise ValueError(f"{label} must be in {bounds}")
    return value


@dataclass(frozen=True)
class Sequence:
    observations: tuple
    reliability: tuple
    flip: float = 0.12
    prior: float = 0.5

    def __post_init__(self):
        if not self.observations or len(self.reliability) != len(self.observations):
            raise ValueError("supply one reliability for each observation in a nonempty series")
        if any(type(y) is not int or y not in (0, 1) for y in self.observations):
            raise ValueError("observations must be binary integers")
        for q in self.reliability:
            probability(q, "reliability", endpoints=False)
        probability(self.flip, "flip")
        probability(self.prior, "prior")

    @classmethod
    def from_json(cls, obj):
        if not isinstance(obj, dict):
            raise ValueError("input must be a JSON object")
        supported = {"observations", "reliability", "flip", "prior"}
        if set(obj) - supported:
            raise ValueError("unknown input fields: " + ", ".join(sorted(set(obj) - supported)))
        ys, qs = obj.get("observations"), obj.get("reliability")
        if not isinstance(ys, list):
            raise ValueError("observations must be an array")
        if not isinstance(qs, list):
            qs = [qs] * len(ys)
        return cls(tuple(ys), tuple(qs), obj.get("flip", 0.12), obj.get("prior", 0.5))


def simulate(seed, regime, steps):
    """Share the latent path and sensor uniforms between synthetic regimes."""
    background, pulses = {"weak": (.64, False), "pulsed": (.58, True)}[regime]
    return simulate_schedule(seed, background, pulses, steps)


def simulate_schedule(seed, background, pulses, steps):
    latent = stream(seed, "hidden")
    sensor = stream(seed, "observations")
    qs = tuple(.98 if pulses and (t + 1) % 7 == 0 else background for t in range(steps))
    hidden = int(latent.random() < 0.5)
    ys = []
    for t, q in enumerate(qs):
        if t and latent.random() < 0.12:
            hidden = 1 - hidden
        ys.append(hidden if sensor.random() < q else 1 - hidden)
    return Sequence(tuple(ys), qs)


def exact_filter(seq):
    # Keep both log masses. A long run of concordant observations may round a
    # floating-point posterior to one before contradictory evidence arrives.
    def log_mass(p):
        return math.log(p) if p else -math.inf

    def log_add(a, b):
        high, low = max(a, b), min(a, b)
        return high if low == -math.inf else high + math.log1p(math.exp(low - high))

    zero, one = log_mass(1 - seq.prior), log_mass(seq.prior)
    stay, flip = log_mass(1 - seq.flip), log_mass(seq.flip)
    for t, (y, q) in enumerate(zip(seq.observations, seq.reliability)):
        if t:
            zero, one = log_add(zero + stay, one + flip), log_add(one + stay, zero + flip)
        match, miss = math.log(q), math.log1p(-q)
        zero += miss if y else match
        one += match if y else miss
        total = log_add(zero, one)
        zero, one = zero - total, one - total
        yield math.exp(one)


def draw_parents(weights, uniforms):
    # Close the final positive interval, including when rounding leaves a
    # gap before one or a small overshoot. Trailing zero weights have no mass.
    last_positive = next(i for i in reversed(range(len(weights))) if weights[i] > 0)
    cdf = [min(total, 1.0) for total in accumulate(weights[:last_positive + 1])]
    cdf[-1] = 1.0
    return [bisect_right(cdf, u) for u in uniforms]


def founder_diversity(founders, weights):
    mass = {}
    for founder, weight in zip(founders, weights):
        mass[founder] = mass.get(founder, 0.0) + weight
    return len(mass), 1 / math.fsum(value * value for value in mass.values())


def filter_series(seq, seed, particles, threshold, measure_families=False):
    """None forces resampling. A numeric threshold uses a strict ESS trigger."""
    if particles < 1:
        raise ValueError("particles must be positive")
    if threshold is not None:
        probability(threshold, "threshold")
    initial = stream(seed, "initial")
    transitions = stream(seed, "proposals")
    resampling = stream(seed, "parent-draws")
    states = [int(initial.random() < seq.prior) for _ in range(particles)]
    founders = list(range(particles))
    log_weights = [0.0] * particles
    trace = []
    for t, (y, q, exact) in enumerate(zip(seq.observations, seq.reliability, exact_filter(seq))):
        if t:
            states = [state ^ int(transitions.random() < seq.flip) for state in states]
        match, miss = math.log(q), math.log1p(-q)
        log_weights = [w + (match if s == y else miss) for w, s in zip(log_weights, states)]
        shift = max(log_weights)
        log_weights = [w - shift for w in log_weights]
        unscaled = [math.exp(w) for w in log_weights]
        normalizer = math.fsum(unscaled)
        weights = [w / normalizer for w in unscaled]
        estimate = math.fsum(w for w, s in zip(weights, states) if s)
        ess = 1 / math.fsum(w * w for w in weights)
        # A mathematically uniform cloud should never cross a strict threshold at one.
        equal = max(log_weights) == min(log_weights)
        if equal:
            ess = float(particles)
        resample = threshold is None or ess < threshold * particles
        # Advance an entire block every time, including times an arm skips selection.
        draws = [resampling.random() for _ in range(particles)]
        if measure_families:
            structural, effective = founder_diversity(founders, weights)
        if resample:
            parents = draw_parents(weights, draws)
            states = [states[i] for i in parents]
            founders = [founders[i] for i in parents]
            log_weights = [0.0] * particles
        trace.append(dict(step=t + 1, observation=y, reliability=q, exact=exact,
                          estimate=estimate, ess_before=ess,
                          resampled=int(resample), founders=len(set(founders))))
        if measure_families:
            trace[-1].update(founders_before=structural, effective_founders_before=effective)
    return trace


def metrics(trace):
    mse = math.fsum((r["estimate"] - r["exact"]) ** 2 for r in trace) / len(trace)
    return dict(rmse=math.sqrt(mse), founders=trace[-1]["founders"],
                resamples=sum(r["resampled"] for r in trace))

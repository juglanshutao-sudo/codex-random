"""Finite Boltzmann rejection with a reusable conditional-completion cache."""
import bisect
import math
import random
import sys
from fractions import Fraction

from partitions import counts, integer_weights, unrank


class CountedRandom(random.Random):
    """Count requested output bits, including randrange retries, excluding seed cost."""

    def __init__(self, seed):
        super().__init__(seed)
        self.bits = 0

    def random(self):
        self.bits += 53
        return super().random()

    def getrandbits(self, k):
        self.bits += k
        return super().getrandbits(k)


def bernoulli(rng, num, den):
    return num == den or (num > 0 and rng.randrange(den) < num)


def prefix_threshold(num, den):
    """Cache the first hexadecimal digit and the remaining exact fraction."""
    digit, remainder = divmod(num << 4, den)
    return digit, remainder, den


def prefix_bernoulli(rng, threshold):
    digit, remainder, den = threshold
    if digit == 16 or (digit == 0 and remainder == 0):
        return digit == 16
    while True:
        draw = rng.getrandbits(4)
        if draw != digit or remainder == 0:
            return draw < digit
        digit, remainder = divmod(remainder << 4, den)


class Sampler:
    def __init__(self, n, k, q, method="window", mode="exact"):
        if not 0 <= k <= n <= 256:
            raise ValueError("require 0 <= k <= n <= 256")
        if method not in ("whole", "window", "dp") or mode not in ("exact", "exact-prefix", "float"):
            raise ValueError("invalid method or mode")
        q = Fraction(q)
        if not 0 < q < 1:
            raise ValueError("q must lie strictly between zero and one")
        self.n, self.k = n, {"whole": 0, "window": k, "dp": n}[method]
        self.method, self.mode = method, mode
        self.rows = counts(n, self.k) if self.k or method == "dp" else []
        if method == "dp":
            return
        if self.k:
            w = integer_weights(self.rows[-1], q)
            self.maximum = max(w)
            self.w = w if mode != "float" else [v / self.maximum for v in w]
            if mode == "exact-prefix":
                self.gates = [prefix_threshold(v, self.maximum) for v in w]
        if mode != "float":
            self.continue_odds = [(q.numerator**j, q.denominator**j)
                                  for j in range(self.k + 1, n + 1)]
            if mode == "exact-prefix":
                self.continue_odds = [prefix_threshold(num, den) for num, den in self.continue_odds]
        else:
            qf = float(q)
            if not 0 < qf < 1:
                raise ValueError("q rounds to a floating-point endpoint")
            self.logq = math.log(qf)
            self.hazard = []
            hazard = 0.0
            for j in range(self.k + 1, n + 1):
                # P(no positive multiplicity on [a,b]) = exp(-sum hazard_j).
                # -expm1 handles q close to one when evaluating 1-q^j.
                log_power = j * self.logq
                h = (-math.log(-math.expm1(log_power)) if log_power > -0.7
                     else -math.log1p(-math.exp(log_power)))
                hazard += h
                self.hazard.append(hazard)

    def propose(self, rng):
        parts, total = [], 0
        if self.mode == "exact":
            for j, (num, den) in enumerate(self.continue_odds, self.k + 1):
                while bernoulli(rng, num, den):
                    total += j
                    if total > self.n:
                        return parts, total
                    parts.append(j)
        elif self.mode == "exact-prefix":
            for j, threshold in enumerate(self.continue_odds, self.k + 1):
                while prefix_bernoulli(rng, threshold):
                    total += j
                    if total > self.n:
                        return parts, total
                    parts.append(j)
        else:
            base, start = 0.0, 0
            while start < len(self.hazard):
                event = base - math.log1p(-rng.random())
                idx = bisect.bisect_right(self.hazard, event, lo=start)
                if idx == len(self.hazard):
                    break
                j = self.k + idx + 1
                m = 1 + int(math.log1p(-rng.random()) / (self.logq * j))
                total += m * j
                if total > self.n:
                    return parts, total
                parts.extend([j] * m)
                start, base = idx + 1, self.hazard[idx]
        return parts, total

    def draw(self, rng, batch, limit=2_000_000, trace_limit=0, keep=True):
        if batch < 1 or limit < 1 or trace_limit < 0:
            raise ValueError("batch and limit must be positive; trace must be nonnegative")
        samples, trace = [], []
        reasons = {"overshoot": 0, "weight": 0}
        attempts = accepted = 0
        while accepted < batch:
            if attempts >= limit:
                raise RuntimeError(f"proposal limit {limit} reached after {accepted}/{batch} accepts")
            attempts += 1
            reason = "accept"
            r = self.n
            if self.method == "dp":
                parts = unrank(self.rows, r, rng.randrange(self.rows[-1][r]))
            else:
                large, total = self.propose(rng)
                r -= total
                if r < 0:
                    reason = "overshoot"
                elif not self.k:
                    if r:
                        reason = "weight"
                    else:
                        parts = large
                else:
                    prob = self.w[r]
                    if self.mode == "exact":
                        ok = bernoulli(rng, prob, self.maximum)
                    elif self.mode == "exact-prefix":
                        ok = prefix_bernoulli(rng, self.gates[r])
                    else:
                        ok = prob == 1.0 or (prob > 0 and rng.random() < prob)
                    if ok:
                        small = unrank(self.rows, r, rng.randrange(self.rows[-1][r]))
                        parts = small + large
                    else:
                        reason = "weight"
            if len(trace) < trace_limit:
                if self.method == "dp":
                    trace.append({"attempt": attempts, "outcome": reason, "partition": parts})
                else:
                    if r < 0:
                        gate = 0.0
                    elif not self.k:
                        gate = float(r == 0)
                    else:
                        gate = self.w[r] / self.maximum if self.mode != "float" else self.w[r]
                    record = {"attempt": attempts, "residual_at_stop": r, "outcome": reason,
                              "large_parts_seen_before_overshoot" if r < 0 else "large_parts": large,
                              "conditional_gate_probability": gate}
                    if r < 0:
                        record["crossing_group_sum"] = self.n - r - sum(large)
                    trace.append(record)
            if reason == "accept":
                accepted += 1
                if keep:
                    samples.append(parts)
            else:
                reasons[reason] += 1
        return {"samples": samples, "attempts": attempts, "accepted": accepted,
                "rejected": reasons, "trace": trace}


def retained_size(obj):
    """Identity-deduplicated CPython size of stored state, excluding runtime/classes."""
    visited = set()

    def visit(v):
        if id(v) in visited:
            return 0
        visited.add(id(v))
        size = sys.getsizeof(v)
        if isinstance(v, dict):
            size += sum(visit(k) + visit(x) for k, x in v.items())
        elif isinstance(v, (list, tuple)):
            size += sum(visit(x) for x in v)
        elif hasattr(v, "__dict__"):
            size += visit(vars(v))
        return size

    return visit(obj)

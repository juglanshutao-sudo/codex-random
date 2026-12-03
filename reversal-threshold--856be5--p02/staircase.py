"""A bounded fixed-budget staircase. All intensities use linear stimulus units."""
from collections import Counter
from dataclasses import dataclass
from math import isfinite, log, sqrt
from random import Random

import numpy as np


TARGET = 1 / sqrt(2)


@dataclass(frozen=True)
class Design:
    low: float = 0.0
    high: float = 8.0
    start: float = 4.0
    step: float = 1.0
    threshold: float = 7.5
    slope: float = 0.9
    guess: float = 0.5
    lapse: float = 0.02
    trials: int = 40
    discard: int = 2

    def __post_init__(self):
        if not all(isfinite(v) for v in vars(self).values()):
            raise ValueError("design values must be finite")
        if not self.low < self.high or not self.low <= self.start <= self.high:
            raise ValueError("require low < high and start inside the stimulus range")
        if not 0 <= self.guess < TARGET < 1 - self.lapse <= 1:
            raise ValueError("require 0 <= guess < target < 1-lapse <= 1")
        if self.slope <= 0 or self.step <= 0:
            raise ValueError("slope and step must be positive")
        if self.trials < 1 or self.discard < 0:
            raise ValueError("trials must be positive and discard nonnegative")

    @property
    def offset(self):
        return log((TARGET - self.guess) / (1 - self.lapse - TARGET))

    def probability(self, x):
        z = self.slope * (x - self.threshold) + self.offset
        return self.guess + (1 - self.guess - self.lapse) * np.exp(-np.logaddexp(0, -z))


@dataclass(frozen=True)
class Trial:
    trial: int
    level: float
    p_correct: float
    correct: int
    streak: int
    command: int
    next_level: float | None
    move: int
    blocked: int
    reversal: int


def simulate(design, seed, responses=None):
    """Return actual presentations. No last, unpresented transition is scored."""
    generator = Random(seed)
    if responses is not None and (len(responses) != design.trials or
                                  any(y not in (0, 1) for y in responses)):
        raise ValueError("responses must supply one binary value per trial")
    result = []
    x, streak, direction = design.start, 0, 0
    probability = {}
    for i in range(design.trials):
        if x not in probability:
            probability[x] = float(design.probability(x))
        p = probability[x]
        y = int(generator.random() < p) if responses is None else responses[i]
        streak = streak + 1 if y else 0
        command = -1 if streak == 2 else 0 if y else 1
        if command:
            streak = 0
        next_level = None
        move = blocked = reversal = 0
        if i + 1 < design.trials:
            proposed = x + command * design.step
            next_level = min(design.high, max(design.low, proposed))
            # Stabilize levels reached by decimal steps next to a device bound.
            if command:
                bound = design.high if command > 0 else design.low
                if abs(next_level - bound) <= 4 * max(abs(np.spacing(bound)), abs(np.spacing(x))):
                    next_level = bound
            move = int(next_level > x) - int(next_level < x)
            blocked = int(bool(command) and move == 0)
            reversal = int(bool(move and direction and move != direction))
            direction = move or direction
        result.append(Trial(i + 1, x, p, y, streak, command, next_level, move, blocked, reversal))
        x = next_level
    return result


def reversal_estimate(trials, discard):
    turns = [r.level for r in trials if r.reversal]
    kept = turns[discard:]
    return len(turns), (sum(kept) / len(kept) if kept else None)


class Likelihood:
    """Maximize the conditional log likelihood on an explicit bounded grid."""
    def __init__(self, design, slope, points=801, bounds=None):
        if not isfinite(slope) or slope <= 0 or points < 3:
            raise ValueError("fit slope must be finite and positive and grid needs >=3 points")
        self.design, self.slope = design, slope
        low, high = bounds if bounds is not None else (design.low, design.high)
        if not (isfinite(low) and isfinite(high) and low < high):
            raise ValueError("fit bounds must be finite and increasing")
        self.grid = np.linspace(low, high, points)
        self._cache = {}

    def contributions(self, level):
        if level not in self._cache:
            d = self.design
            z = self.slope * (level - self.grid) + d.offset
            span = log(1 - d.guess - d.lapse)
            guess = log(d.guess) if d.guess else -np.inf
            lapse = log(d.lapse) if d.lapse else -np.inf
            # Stable even for zero guess/lapse and extreme logistic arguments.
            log_yes = np.logaddexp(guess, span - np.logaddexp(0, -z))
            log_no = np.logaddexp(lapse, span - np.logaddexp(0, z))
            self._cache[level] = (log_no, log_yes)
        return self._cache[level]

    def fit(self, trials):
        profile = np.zeros_like(self.grid)
        for (level, y), n in Counter((r.level, r.correct) for r in trials).items():
            profile += n * self.contributions(level)[y]
        peak = profile.max()
        ties = np.flatnonzero(profile == peak)
        if len(ties) != 1:
            return None, "tied", profile
        i = int(ties[0])
        status = "lower" if i == 0 else "upper" if i == len(self.grid) - 1 else "interior"
        return float(self.grid[i]), status, profile

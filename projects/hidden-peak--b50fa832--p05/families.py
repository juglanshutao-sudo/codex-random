"""Synthetic family definitions and reproducible case generation."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from math import cos, exp, isfinite, pi, sin
from random import Random

DENOMS = (1024, 128, 64, 16)
CAPS = (33, 65, 129, 257)
SHAPES = ("triangle", "box", "cosine", "beta")
CONTROLS = ("constant", "linear", "cubic", "exponential")


def seed(*tokens):
    key = "/".join(str(t) for t in ("hidden-peak-v1", *tokens))
    return int.from_bytes(sha256(key.encode()).digest()[:8], "big")


def density(shape, t):
    if t <= 0 or t >= 1:
        return 0.0
    if shape == "triangle":
        return 4 * min(t, 1 - t)
    if shape == "cosine":
        return 1 - cos(2 * pi * t)
    if shape == "box":
        return 1.0
    return 30 * t * (1 - t) ** 4


def cdf(shape, t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    if shape == "triangle":
        return 2 * t * t if t <= 0.5 else 1 - 2 * (1 - t) ** 2
    if shape == "cosine":
        return t - sin(2 * pi * t) / (2 * pi)
    if shape == "box":
        return t
    return 1 - (1 - t) ** 5 * (1 + 5 * t)


@dataclass(frozen=True)
class Case:
    id: str
    split: str
    shape: str
    width: float
    centers: tuple
    slope: bool

    def __post_init__(self):
        if self.shape in CONTROLS and not self.centers:
            return
        if self.shape not in SHAPES or not 0 < self.width <= 1:
            raise ValueError("invalid profile or support width")
        if not self.centers or not all(isfinite(c) and 0 <= c <= 1 for c in self.centers):
            raise ValueError("centers must be in the finite unit interval")

    def function(self):
        if self.shape == "constant":
            return lambda x: 1.0
        if self.shape == "linear":
            return lambda x: 0.25 + 0.75 * x
        if self.shape == "cubic":
            return lambda x: x ** 3
        if self.shape == "exponential":
            return exp
        shape, width = self.shape, self.width
        lefts = [c - width / 2 for c in self.centers]
        norm = 1 / (len(lefts) * width)

        def evaluate(x):
            y = 0.25 + 0.75 * x if self.slope else 0.0
            for left in lefts:
                if left < x < left + width:
                    y += norm * density(shape, (x - left) / width)
            return y

        return evaluate

    def truth(self):
        if self.shape in CONTROLS:
            return dict(constant=1, linear=0.625, cubic=0.25, exponential=exp(1)-1)[self.shape]
        base = 0.625 if self.slope else 0.0
        masses = []
        for center in self.centers:
            a = center - self.width / 2
            masses.append(cdf(self.shape, (1 - a) / self.width) - cdf(self.shape, -a / self.width))
        return base + sum(masses) / len(masses)

    def hit(self, samples):
        return any(c-self.width/2 < x < c+self.width/2 for c in self.centers for x in samples)


def cases():
    def block(split, shape, d, peaks, slope, count):
        tag = f"{split}-{shape}-{d}-{peaks}-{int(slope)}"
        rng = Random(seed(tag))
        for i in range(count):
            centers = tuple(rng.random() for _ in range(peaks))
            yield Case(f"{tag}-{i:04d}", split, shape, 1/d, centers, slope)

    for d in (128, 64):
        yield from block("primary", "triangle", d, 1, False, 1000)
    for d, shape, peaks, slope in product(DENOMS, SHAPES[:3], (1, 2), (False, True)):
        yield from block("matrix", shape, d, peaks, slope, 32)
    for d in DENOMS:
        yield from block("holdout", "beta", d, 1, True, 64)
        w = 1/d
        for i, loc in enumerate((0, w/8, 1-w/8, 1, .5, .25, 1/64, 1/256, .5+1/256)):
            yield Case(f"stress-{d}-{i}", "stress", "triangle", w, (loc,), False)
    for shape in CONTROLS:
        yield Case("control-"+shape, "control", shape, 0.0, (), False)

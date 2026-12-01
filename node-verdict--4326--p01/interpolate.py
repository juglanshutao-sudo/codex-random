"""Paired interpolation experiments on [-1, 1], using only Python's stdlib."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Layout:
    nodes: tuple
    weights: tuple

    def basis(self, x):
        if not math.isfinite(x) or not -1 <= x <= 1:
            raise ValueError("query must be finite and in [-1, 1]")
        distances = [x - node for node in self.nodes]
        nearest = min(range(len(distances)), key=lambda i: abs(distances[i]))
        scale = distances[nearest]
        if scale == 0.0:
            return tuple(float(j == nearest) for j in range(len(distances)))
        # Scaling by the nearest distance also handles subnormal node offsets.
        terms = [w * (scale / d) for w, d in zip(self.weights, distances)]
        total = math.fsum(terms)
        return tuple(term / total for term in terms)


def layout(name, degree):
    if type(degree) is not int or not 1 <= degree <= 24:
        raise ValueError("degree must be an integer between 1 and 24")
    if name == "uniform":
        nodes = [(2 * j - degree) / degree for j in range(degree + 1)]
        weights = [(-1) ** j * math.comb(degree, j) for j in range(degree + 1)]
    elif name == "lobatto":
        # Enforce the exact endpoint, reflection and midpoint identities.
        nodes = [-math.cos(math.pi * j / degree) for j in range(degree + 1)]
        for j in range((degree + 1) // 2):
            nodes[degree - j] = -nodes[j]
        if degree % 2 == 0:
            nodes[degree // 2] = 0.0
        weights = [(-1) ** j * (0.5 if j in (0, degree) else 1.0)
                   for j in range(degree + 1)]
    else:
        raise ValueError("layout must be uniform or lobatto")
    return Layout(tuple(nodes), tuple(weights))


def interpolate(basis, values):
    return math.fsum(b * y for b, y in zip(basis, values, strict=True))


def runge(x):
    return 1.0 / (1.0 + 25.0 * x * x)


FUNCTIONS = {"runge": runge, "cusp": abs, "cosine": math.cos}

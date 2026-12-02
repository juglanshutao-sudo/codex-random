"""Open two-node Gauss–Legendre panels and fixed-work refinement on [0, 1]."""

from collections.abc import Callable
from dataclasses import dataclass
from math import floor, fsum, isfinite, sqrt

Function = Callable[[float], float]
OFFSET = 1 / sqrt(3)
METHODS = ("uniform", "aligned-uniform", "adaptive", "aligned-adaptive")


@dataclass(frozen=True)
class Panel:
    left: float
    right: float
    coarse: float
    left_estimate: float
    right_estimate: float

    @property
    def estimate(self):
        return self.left_estimate + self.right_estimate

    @property
    def priority(self):
        return abs(self.estimate - self.coarse)


@dataclass(frozen=True)
class Result:
    estimate: float
    calls: int
    panels: tuple[Panel, ...] = ()
    splits: tuple[Panel, ...] = ()


def gl2(f: Function, a: float, b: float) -> float:
    half = (b - a) / 2
    mid = a + half
    left = mid - half * OFFSET
    right = mid + half * OFFSET
    if not a < left < right < b:
        raise ValueError(f"panel [{a}, {b}] cannot represent two distinct interior nodes")
    return half * (f(left) + f(right))


def scored(f, a, b, coarse):
    mid = (a + b) / 2
    return Panel(a, b, coarse, gl2(f, a, mid), gl2(f, mid, b))


def adaptive(f, budget, point):
    edges = (0.0, point, 1.0)
    leaves = [scored(f, a, b, gl2(f, a, b)) for a, b in zip(edges, edges[1:])]
    splits = []
    for _ in range((budget - 12) // 8):
        # Break score ties by width, then by leftmost position.
        index = max(range(len(leaves)), key=lambda i: (
            leaves[i].priority, leaves[i].right - leaves[i].left, -leaves[i].left))
        parent = leaves.pop(index)
        splits.append(parent)
        mid = (parent.left + parent.right) / 2
        leaves[index:index] = [
            scored(f, parent.left, mid, parent.left_estimate),
            scored(f, mid, parent.right, parent.right_estimate),
        ]
    return fsum(p.estimate for p in leaves), tuple(leaves), tuple(splits)


def fixed(f, budget, point):
    n = budget // 2
    if point is None:
        groups = [(0.0, 1.0, n)]
    else:
        left_n = min(n - 1, max(1, floor(n * point + 0.5)))
        groups = [(0.0, point, left_n), (point, 1.0, n - left_n)]
    values = []
    for a, b, count in groups:
        edges = [a + (b - a) * j / count for j in range(count)] + [b]
        values.extend(gl2(f, start, end) for start, end in zip(edges, edges[1:]))
    return fsum(values)


def integrate(f: Function, method: str, budget: int, hint: float) -> Result:
    if method not in METHODS:
        raise ValueError(f"unknown method: {method}")
    if type(budget) is not int or budget < 12 or (budget - 12) % 8:
        raise ValueError("budget must be 12 + 8k evaluations, for integer k >= 0")
    if not isfinite(hint) or not 0 < hint < 1:
        raise ValueError("hint must be finite and strictly between 0 and 1")
    calls = 0

    def measured(x):
        nonlocal calls
        calls += 1
        y = f(x)
        if not isfinite(y):
            raise ValueError(f"nonfinite integrand at {x}")
        return y

    leaves, splits = (), ()
    if method in ("uniform", "aligned-uniform"):
        estimate = fixed(measured, budget, hint if method == "aligned-uniform" else None)
    else:
        initial = hint if method == "aligned-adaptive" else 0.5
        estimate, leaves, splits = adaptive(measured, budget, initial)
    if calls != budget:
        raise RuntimeError(f"{method} used {calls} calls against budget {budget}")
    return Result(estimate, calls, leaves, splits)

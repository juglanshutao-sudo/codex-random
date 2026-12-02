"""Arithmetic kernels and exact error accounting for sample variance."""
from dataclasses import dataclass, asdict
from fractions import Fraction
import math
import random


@dataclass(frozen=True)
class State:
    n: int = 0
    mean: float = 0.
    m2: float = 0.


def summarize(values):
    n, mean, m2 = 0, 0., 0.
    for x in values:
        n += 1
        delta = x - mean
        mean += delta / n
        m2 += delta * (x - mean)
    return State(n, mean, m2)


def merge(a, b):
    if not a.n:
        return b
    if not b.n:
        return a
    n = a.n + b.n
    delta = b.mean - a.mean
    weight = b.n / n
    return State(n, a.mean + delta * weight, a.m2 + b.m2 + delta * delta * (a.n * weight))


def finite(x):
    return x if math.isfinite(x) else None


def snapshot(state):
    return {k: finite(v) for k, v in asdict(state).items()}


def reduce_tree(leaves, shape, record):
    nodes = list(enumerate(leaves))
    events = []
    next_id = len(nodes)

    def join(a, b):
        nonlocal next_id
        state = merge(a[1], b[1])
        node = (next_id, state)
        if record:
            events.append(dict(id=next_id, left=a[0], right=b[0], **snapshot(state)))
        next_id += 1
        return node

    if shape == "left":
        root = nodes[0]
        for node in nodes[1:]:
            root = join(root, node)
    elif shape == "balanced":
        while len(nodes) > 1:
            pairs = [join(nodes[i], nodes[i + 1]) for i in range(0, len(nodes) - 1, 2)]
            nodes = pairs + (nodes[-1:] if len(nodes) % 2 else [])
        root = nodes[0]
    else:
        raise ValueError("unknown reduction tree")
    return root[1], events


def estimates(values, chunk, trace=False):
    n = len(values)
    if n < 2 or chunk < 1:
        raise ValueError("sample variance requires at least two samples and a positive chunk size")
    if any(not math.isfinite(x) for x in values):
        raise ValueError("samples must be finite binary64 values")

    total, squares = 0., 0.
    for x in values:
        total += x
        squares += x * x
    raw = (squares - total * (total / n)) / (n - 1)
    try:
        center = math.fsum(values) / n
        two_pass = math.fsum((x - center) * (x - center) for x in values) / (n - 1)
    except (OverflowError, ValueError):
        two_pass = None

    results = dict(raw=finite(raw), two_pass=finite(two_pass) if two_pass is not None else None,
                   welford=finite(summarize(values).m2 / (n - 1)))
    leaves = [summarize(values[start:start + chunk]) for start in range(0, n, chunk)]
    traces = {}
    if trace:
        traces["leaves"] = [dict(id=i, start=i * chunk, **snapshot(leaf))
                            for i, leaf in enumerate(leaves)]
    for shape in ("balanced", "left"):
        root, events = reduce_tree(leaves, shape, trace)
        results[shape] = finite(root.m2 / (n - 1))
        if trace:
            traces[shape] = events
    return results, traces


def exact_variance(xs):
    n = len(xs)
    if n < 2:
        raise ValueError("sample variance requires at least two samples")
    center = sum(xs, Fraction(0)) / n
    return sum(((x - center)**2 for x in xs), Fraction(0)) / (n - 1)


def rounded(q):
    try:
        return float(q)
    except OverflowError:
        return None


def measure(value, reference):
    if value is None:
        return dict(status="nonfinite arithmetic", value=None)
    absolute = abs(Fraction.from_float(value) - reference)
    relative = absolute / reference if reference else None
    return dict(status="ok", value=value, absolute=rounded(absolute), absolute_exact=str(absolute),
                relative=rounded(relative) if relative is not None else None,
                relative_exact=str(relative) if relative is not None else None)


def source_sample(seed, count, offset):
    rng = random.Random(seed)
    return [offset + Fraction(rng.randint(-1732, 1732), 1000) for _ in range(count)]


def shifted_corrected(values):
    """Estimate in translated coordinates and correct for the rounded mean of the offsets."""
    pivot = values[0]
    try:
        offsets = [x - pivot for x in values]
        center = math.fsum(offsets) / len(offsets)
        residuals = [d - center for d in offsets]
        squares = math.fsum(r * r for r in residuals)
        remainder = math.fsum(residuals)
        corrected = squares - remainder * (remainder / len(values))
        return finite(corrected / (len(values) - 1))
    except (OverflowError, ValueError):
        return None


def analyze(source, order="given", seed=0, chunk=16, trace=False, shifted=False):
    if len(source) < 2:
        raise ValueError("sample variance requires at least two samples")
    try:
        values = [float(x) for x in source]
    except OverflowError as e:
        raise ValueError("sample outside finite binary64 range") from e
    if order == "sorted":
        values.sort()
    elif order == "shuffled":
        random.Random(seed + 7919).shuffle(values)
    elif order != "given":
        raise ValueError("unknown stream order")
    estimates_by_method, traces = estimates(values, chunk, trace)
    if shifted:
        estimates_by_method["shifted_corrected"] = shifted_corrected(values)
    reference = exact_variance([Fraction.from_float(x) for x in values])
    intended = exact_variance(source)
    return dict(n=len(values), chunk=chunk, order=order, seed=seed,
                distinct_stored=len(set(values)), reference_exact=str(reference),
                reference_approx=rounded(reference), source_variance_exact=str(intended),
                storage_variance_delta_exact=str(reference - intended),
                methods={k: measure(v, reference) for k,v in estimates_by_method.items()},
                trace=traces)

"""CTC prefix beam search in log space with index zero reserved for blank."""
import math

import numpy as np


def collapse(path):
    labels = []
    previous = None
    for label in path:
        if label and label != previous:
            labels.append(int(label))
        previous = label
    return tuple(labels)


def logsum(a, b):
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    hi, lo = max(a, b), min(a, b)
    return hi + math.log1p(math.exp(lo-hi))


def prefix_beam(matrix, width=24):
    """Return (prefix, retained log mass); pruning may discard other alignments."""
    if type(width) is not int or width < 1:
        raise ValueError("width must be a positive integer")
    p = np.asarray(matrix, dtype=float)
    if p.ndim != 2 or p.shape[1] < 2 or not np.isfinite(p).all() or (p < 0).any():
        raise ValueError("expected a nonnegative finite frame probability matrix")
    if not np.allclose(p.sum(axis=1), 1, atol=1e-8, rtol=0):
        raise ValueError("each probability row must sum to one")
    beams = {(): (0., -math.inf)}
    for row in p:
        scores = [(i, math.log(v)) for i, v in enumerate(row) if v]
        next_beams = {}
        def add(prefix, end, score):
            if score == -math.inf:
                return
            mass = next_beams.setdefault(prefix, [-math.inf, -math.inf])
            mass[end] = logsum(mass[end], score)
        for prefix, (blank, emitting) in beams.items():
            both = logsum(blank, emitting)
            for c, prob in scores:
                if c == 0:
                    add(prefix, 0, both + prob)
                elif prefix and c == prefix[-1]:
                    add(prefix, 1, emitting + prob)
                    add(prefix + (c,), 1, blank + prob)
                else:
                    add(prefix + (c,), 1, both + prob)
        best = sorted(next_beams, key=lambda k: (-logsum(*next_beams[k]), k))
        beams = {prefix: next_beams[prefix] for prefix in best[:width]}
    return sorted(((k, logsum(*v)) for k,v in beams.items()), key=lambda kv: (-kv[1], kv[0]))


def forced_path(probabilities, prefix):
    """Maximum-likelihood frame path constrained to collapse to this prefix."""
    frame_count = len(probabilities)
    if any(c < 1 or c >= probabilities.shape[1] for c in prefix):
        raise ValueError("invalid forced label")
    minimum = len(prefix) + sum(a == b for a, b in zip(prefix, prefix[1:]))
    if minimum > frame_count:
        raise ValueError("too few frames for the requested sequence")
    labels = np.zeros(2 * len(prefix) + 1, dtype=int)
    labels[1::2] = prefix
    allow_skip = np.zeros(len(labels), dtype=bool)
    allow_skip[2:] = (labels[2:] != 0) & (labels[2:] != labels[:-2])
    with np.errstate(divide="ignore"):
        emission = np.log(probabilities)
    previous = np.full(len(labels), -np.inf)
    previous[0] = 0.
    back = np.empty((frame_count, len(labels)), dtype=np.uint8)
    choices = np.full((3, len(labels)), -np.inf)
    for t in range(frame_count):
        choices[0] = previous
        choices[1, 1:] = previous[:-1]
        choices[2, 2:] = np.where(allow_skip[2:], previous[:-2], -np.inf)
        back[t] = np.argmax(choices, axis=0)
        previous = choices.max(axis=0) + emission[t, labels]
    state = len(labels) - 1
    if state and previous[state - 1] > previous[state]:
        state -= 1
    if not np.isfinite(previous[state]):
        raise ValueError("requested sequence has no positive-probability alignment")
    path = np.zeros(frame_count, dtype=int)
    for t in reversed(range(frame_count)):
        path[t] = labels[state]
        state -= int(back[t, state])
    return path

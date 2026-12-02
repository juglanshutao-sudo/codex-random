"""Sample a Newton basin and its angular travel about the captured root."""
from dataclasses import dataclass
import json
import re
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Edition:
    roots: tuple
    inks: tuple
    half_window: float
    steps: int
    tolerance: float

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text())
        try:
            coords = np.asarray(data["roots"], dtype=float)
            inks = data["inks"]
            half, steps, tolerance = data["half_window"], data["steps"], data["tolerance"]
            if coords.shape != (3, 2) or not np.all(np.isfinite(coords)):
                raise ValueError("three finite root coordinate pairs required")
            if not isinstance(inks, list) or len(inks) != 3 or not all(
                isinstance(i, str) and re.fullmatch(r"#[\da-fA-F]{6}", i) for i in inks
            ):
                raise ValueError("three #RRGGBB inks required")
            if type(steps) != int or not 1 <= steps <= 200:
                raise ValueError("steps must be an integer from 1 to 200")
            if not (1e-3 <= half <= 1e3 and 1e-12 <= tolerance <= half * 1e-3):
                raise ValueError("unsupported window or tolerance")
            roots = tuple(coords[:, 0] + 1j * coords[:, 1])
            a, b, c = roots
            m, radius = (a+b)/2, abs(a-b)/2
            if radius < 5*tolerance or abs(abs(c-m)-radius) < 10*tolerance:
                raise ValueError("root tracks must stay separated")
            if max(abs(m.real)+radius, abs(m.imag)+radius, abs(c.real), abs(c.imag)) >= half:
                raise ValueError("root tracks must fit inside the window")
            return cls(roots, tuple(inks), half, steps, tolerance)
        except (KeyError, TypeError, OverflowError) as exc:
            raise ValueError("invalid edition specification") from exc

    def at(self, t):
        a, b, c = self.roots
        if t == 0:
            return np.array([a, b, c])
        if t == 1:
            return np.array([b, a, c])
        midpoint = (a+b)/2
        d = (a-b)/2 * np.exp(1j * np.pi * t)
        return np.array([midpoint+d, midpoint-d, c])


def samples(size, half):
    axis = ((np.arange(size) + .5) * 2 / size - 1) * half
    return axis[None, :] + 1j * axis[::-1, None]


def field(starts, roots, limit, tolerance, *, trajectory=None):
    """Return root IDs (-1 unknown), accepted step, and signed travel in radians."""
    shape = np.shape(starts)
    z = np.asarray(starts, dtype=complex).ravel().copy()
    if trajectory is not None:
        if z.size != 1:
            raise ValueError("one start required for a trajectory")
        trajectory.append(complex(z[0]))
    root_id = np.full(z.size, -1, dtype=np.int8)
    steps = np.zeros(z.size, dtype=np.uint8)
    totals = np.zeros((z.size, 3))
    angle = np.zeros(z.size)
    live = np.arange(z.size)
    # Canonical ordering makes the arithmetic identical after a root exchange.
    order = np.lexsort((roots.imag, roots.real))
    for n in range(limit + 1):
        if not live.size:
            break
        deltas = z[live, None] - roots
        distance = np.abs(deltas)
        nearest = distance.argmin(axis=1)
        reached = distance[np.arange(len(live)), nearest] <= tolerance
        done, ids = live[reached], nearest[reached]
        root_id[done], steps[done], angle[done] = ids, n, totals[done, ids]
        if n == limit:
            break
        live, deltas = live[~reached], deltas[~reached]
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            reciprocal = 1 / deltas[:, order]
            den = reciprocal.sum(axis=1)
            # Reject cancellation at poles relative to the local operand scale.
            valid = np.abs(den) > (16*np.finfo(float).eps * abs(reciprocal).sum(axis=1))
            live, deltas = live[valid], deltas[valid]
            nxt = z[live] - 1/den[valid]
            finite = np.isfinite(nxt)
            live, deltas, nxt = live[finite], deltas[finite], nxt[finite]
            next_delta = nxt[:, None] - roots
            product = next_delta * np.conj(deltas)
            increments = np.angle(product)
            # At the capture disk the endpoint phase is unstable. A diametral
            # step has no preferred handedness. Exclude both from the integral.
            ambiguous = (abs(next_delta) <= tolerance) | (
                (product.real < 0) & (abs(product.imag) <= 1e-14 * abs(product)))
            totals[live] += np.where(ambiguous, 0, increments)
        z[live] = nxt
        if trajectory is not None and live.size:
            trajectory.append(complex(nxt[0]))
    return tuple(a.reshape(shape) for a in (root_id, steps, angle))


def counts(ids, turns):
    return {
        "roots": [int(np.count_nonzero(ids == i)) for i in range(3)],
        "unresolved": int(np.count_nonzero(ids < 0)),
        "ccw": int(np.count_nonzero((ids >= 0) & (turns > 1e-10))),
        "cw": int(np.count_nonzero((ids >= 0) & (turns < -1e-10))),
        "neutral": int(np.count_nonzero((ids >= 0) & (abs(turns) <= 1e-10)))
    }


if __name__ == "__main__":
    ed = Edition.load(Path(__file__).with_name("edition.json"))
    grid = samples(96, ed.half_window)
    ids_by_time = []
    for t in (0, .5, 1):
        ids, _, turns = field(grid, ed.at(t), ed.steps, ed.tolerance)
        ids_by_time.append(ids)
        print(t, counts(ids, turns))
    mapped = np.choose(ids_by_time[0]+1, [-1, 1, 0, 2])
    print("endpoint geometry differences", np.count_nonzero(mapped != ids_by_time[-1]))

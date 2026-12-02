"""V0: compare geometric intersections against equal temperament independently."""
from math import dist
import json
from fan_geometry import Board, Spec, division


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def intersect(a, b, c, d):
    v, w = sub(b, a), sub(d, c)
    t = cross(sub(c, a), w) / cross(v, w)
    return (a[0] + t * v[0], a[1] + t * v[1])


def probe(spec):
    board = Board(spec)
    errors = []
    slopes = []
    for k in range(spec.frets + 1):
        a, b = board.crossline(division(k))
        slopes.append((b[1] - a[1]) / (b[0] - a[0]))
        for string in range(1, spec.strings + 1):
            u = board.string_parameter(string)
            n, s = board.point(u, 0), board.point(u, 1)
            p = intersect(a, b, n, s)
            errors.append(abs(dist(p, s) - dist(n, s) / (2**(k/12))))
    checks = dict(max_residual_mm=max(errors), neutral_dy_dx=slopes[spec.neutral],
                  max_abs_dy_dx=max(map(abs, slopes)), frets=spec.frets, strings=spec.strings,
                  treble_mm=board.scale(1), bass_mm=board.scale(0))
    assert checks["max_residual_mm"] < 1e-9 and abs(checks["neutral_dy_dx"]) < 1e-10
    assert abs(checks["treble_mm"] - spec.treble) < 1e-9 and abs(checks["bass_mm"] - spec.bass) < 1e-9
    if spec.treble == spec.bass:
        assert checks["max_abs_dy_dx"] < 1e-10
    return checks


if __name__ == "__main__":
    print(json.dumps({name: probe(spec) for name, spec in (
        ("fan", Spec()), ("equal_with_taper", Spec(treble=648, bass=648)),
        ("reversed", Spec(treble=700, bass=600, strings=9, neutral=0)),
        ("rectangle", Spec(treble=648, bass=648, bridge_spread=35, neutral=24)),
    )}, indent=2))

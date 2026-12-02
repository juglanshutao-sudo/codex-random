"""Side-by-side equivalent-input benchmark of former endpoint sweep and current full pipeline."""
import json
from pathlib import Path
import platform
import random
import statistics
import sys
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import span_foundry as sf


def flat(changes):
    return sf._flat_sweep(changes, sorted(changes))


def former_measure(bands):
    """V1 measured internal horizontal edges by constructing symmetric differences."""
    area = perimeter = 0
    previous_y, previous_runs = None, ()
    for y0, y1, runs in bands:
        width = sf._width(runs)
        height = y1 - y0
        area += width * height
        perimeter += 2 * height * len(runs)
        if previous_y == y0:
            perimeter += sf._width(sf._runs_op(previous_runs, runs, "xor"))
        else:
            perimeter += sf._width(previous_runs) + width
        previous_y, previous_runs = y1, runs
    return area, perimeter + sf._width(previous_runs)


def cases():
    for n in (300, 600, 1200):
        yield "review-nested", [[i, i, 2*n-i, 2*n-i] for i in range(n)]
    rng = random.Random(7014)
    rects = []
    for _ in range(700):
        x, y = rng.randrange(1000), rng.randrange(1000)
        rects.append([x, y, x+rng.randrange(100, 600), y+rng.randrange(100, 600)])
    yield "random-overlap", rects
    yield "sparse-60-digits", [[4*i*10**60, 4*i, 4*i*10**60+2, 4*i+3] for i in range(4096)]
    # Horizontal bars alternate with a large number of isolated vertical bars.
    n = 120
    yield "crosshatch", ([[2*i, 0, 2*i+1, 2*n] for i in range(n)] +
                         [[0, 2*i, 2*n, 2*i+1] for i in range(n)])
    # One narrow bar moves at a single y while many unrelated bars remain fixed.
    yield "changing-comb", ([[3*i, 0, 3*i+1, 500] for i in range(80)] +
                            [[250+i%2, i, 251+i%2, i+1] for i in range(500)])


def main():
    print(json.dumps(dict(python=platform.python_version(), machine=platform.machine(), runs=5,
                          seed=7014, statistic="median of alternating full evaluation, milliseconds")))
    adaptive, measure = sf._sweep, sf._measure
    for name, rects in cases():
        doc = {"rects": rects}
        with patch.multiple(sf, _sweep=flat, _measure=former_measure):
            expected = sf.evaluate(doc)
        assert sf.evaluate(doc) == expected
        samples = [[], []]
        for i in range(5):
            for k in ((0, 1) if i % 2 == 0 else (1, 0)):
                with patch.multiple(sf, _sweep=(flat, adaptive)[k], _measure=(former_measure, measure)[k]):
                    start = perf_counter()
                    result = sf.evaluate(doc)
                    elapsed = 1000 * (perf_counter() - start)
                assert result == expected
                samples[k].append(round(elapsed, 3))
        old, new = map(statistics.median, samples)
        print(json.dumps(dict(case=name, rectangles=len(rects), bands=len(expected["bands"]),
                              spans=sum(len(b[2]) for b in expected["bands"]), area=expected["area"],
                              perimeter=expected["perimeter"], flat_ms=samples[0], adaptive_ms=samples[1],
                              flat_median=old, adaptive_median=new, ratio=round(old/new, 3))))


if __name__ == "__main__":
    main()

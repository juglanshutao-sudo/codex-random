"""Reproducible, descriptive timings. No time threshold is asserted."""
import json
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from span_foundry import evaluate


def sample(label, rects):
    times = []
    for _ in range(5):
        start = perf_counter()
        result = evaluate({"rects": rects})
        times.append(round(1000 * (perf_counter() - start), 3))
    return dict(case=label, rectangles=len(rects), bands=len(result["bands"]),
                output_spans=sum(len(b[2]) for b in result["bands"]), area=result["area"],
                perimeter=result["perimeter"], milliseconds=times, median_ms=statistics.median(times))


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "machine": platform.machine()}))
    for n in (1, 10**60):
        print(json.dumps(sample(f"separated gap factor {n}", [[i*4*n, i*4*n, i*4*n+2, i*4*n+3]
                                                             for i in range(4096)])))
    # The covering box hides these interior changes; output is constant as events increase.
    for n in (300, 600):
        rects = [[0, 0, 4*n, 4*n]] + [[i, i, 4*n-i, 4*n-i] for i in range(1, n)]
        print(json.dumps(sample("nested redundant events", rects)))

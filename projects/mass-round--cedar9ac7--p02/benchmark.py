"""Measured exact-vector vs boundary sweep; powers of two yield distinct phase cuts."""
from fractions import Fraction as F
import json
import platform
from time import perf_counter

from group_sweep import group_law
from mass_round import analyze


def timed(run):
    start = perf_counter()
    result = run()
    return result, round(perf_counter() - start, 6)


if __name__ == "__main__":
    results = []
    for n in (32, 128, 256, 16384):
        rows = [(f"row-{i}", "AB"[i%2], F(7, n)) for i in range(n)]
        fast, t_fast = timed(lambda: group_law(rows, "A"))
        result = dict(rows=n, phase_intervals=n, sweep_seconds=t_fast,
                      group_law=fast["group_distribution"])
        if n <= 256:
            slow, t_slow = timed(lambda: analyze(rows, "A"))
            assert slow["systematic"]["group_distribution"] == fast["group_distribution"]
            result["full_report_seconds"] = t_slow
        results.append(result)
    print(json.dumps(dict(python=platform.python_version(), platform=platform.platform(),
                          results=results), indent=2))

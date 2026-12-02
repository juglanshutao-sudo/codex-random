"""Compare the one-pass interval diagnostic with an independent restart-per-left-bound search."""
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import side_index as si


def restart_per_start(sides, cards):
    best = len(cards) + 1
    windows = []
    for start in range(len(cards)):
        lowest = 0
        for end in range(start, len(cards)):
            c = cards[end]
            if end > start and cards[end - 1].local > c.local:
                lowest += 1
            while lowest < len(sides) and not si.allowed(c, sides[lowest]):
                lowest += 1
            if lowest == len(sides):
                width = end - start + 1
                if width < best:
                    windows = []
                    best = width
                if width == best:
                    windows.append((start, end))
                break
    return windows


def run(n, k, compare):
    sides = [si.Side(str(s), n + 1, s * (n + 1), "bench") for s in range(k)]
    cards = [si.Entry(str(i), i, "", "stable prefix", "", "bench") for i in range(n - 1)]
    cards.append(si.Entry(str(n - 1), n + 1, "", "endpoint", "", "bench"))
    results = {}
    for name, method in [("single_scan", si.conflict_intervals), ("restart_per_start", restart_per_start)]:
        if name == "restart_per_start" and not compare:
            continue
        durations = []
        for _ in range(3):
            start = time.perf_counter()
            result = method(sides, cards)
            durations.append(time.perf_counter() - start)
            if name == "single_scan":
                result = [(r["from_row"] - 1, r["to_row"] - 1) for r in result["shortest_windows"]]
            assert result == [(n - 1, n - 1)]
        results[name] = {"seconds": durations, "median_seconds": statistics.median(durations)}
    print(json.dumps({"cards": n, "sides": k, "first_prefix_cards": n, "shortest_cards": 1,
                      "times": results}))


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "machine": platform.machine(),
                      "data": "ordered millisecond starts; final card at excluded side endpoint"}))
    run(500, 8, True)
    run(1200, 8, True)
    run(10000, 32, False)

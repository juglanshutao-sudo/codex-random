"""V3 控制实验。每次运行前清空缓存，其余搜索路径、模式和上限相同。"""
import json
import platform
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import orders


def run_case(basis):
    cached = orders.relative_order
    plain = cached.__wrapped__
    timings = {"baseline": [], "cached": []}
    report = None
    try:
        for run in range(3):
            modes = ["baseline", "cached"] if run % 2 == 0 else ["cached", "baseline"]
            for mode in modes:
                cached.cache_clear()
                orders.positions.cache_clear()
                orders.relative_order = cached if mode == "cached" else plain
                start = perf_counter()
                result = orders.enumerate_class(9, [basis], 0)
                timings[mode].append(round(perf_counter() - start, 6))
                if mode == "cached":
                    hits, misses, capacity, retained = cached.cache_info()
                if report is None:
                    report = result
                assert result == report
    finally:
        orders.relative_order = cached
    return {"basis": [basis], "order": 9, "full_report_equal": True,
            "accepted": report["levels"][-1]["accepted"], "seconds": timings,
            "median_speedup": round(median(timings["baseline"])/median(timings["cached"]), 2),
            "cache_hits": hits, "cache_misses": misses, "capacity": capacity, "retained": retained}


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(),
                      "cases": [run_case(tuple(range(1, k + 1))) for k in (3, 4, 5)]}, indent=2))

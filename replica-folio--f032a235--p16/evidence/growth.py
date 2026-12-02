"""Measure uncompressed history at constant visible length; invoke as a module."""
import csv
import json
import platform
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

from folio import Replica


def measure(rounds):
    origin = Replica("churn", "editor")
    origin.insert(0, "abcdefghijklmnopqrstuvwxyzABCDEF")
    for i in range(rounds):
        origin.delete(0)
        origin.insert(31, chr(ord("a") + i % 26))
    wire = json.dumps(origin.export(), ensure_ascii=False, separators=(",", ":")).encode()
    elapsed, peak_kib = [], []
    for _ in range(3):
        tracemalloc.start()
        t = perf_counter_ns()
        fresh = Replica("churn", "reader")
        fresh.receive(json.loads(wire))
        assert fresh.text == origin.text
        elapsed.append((perf_counter_ns() - t) / 1e6)
        peak_kib.append(tracemalloc.get_traced_memory()[1] / 1024)
        tracemalloc.stop()
    return [rounds, len(origin.text), len(origin.export()["ops"]),
            sum(cut for _, _, cut in origin.nodes()), len(wire),
            f"{median(elapsed):.2f}", f"{median(peak_kib):.1f}", platform.python_version()]


if __name__ == "__main__":
    result = csv.writer(sys.stdout, lineterminator="\n")
    result.writerow(["delete_insert_rounds","visible_scalars","operations","tombstones",
                     "log_utf8_bytes","replay_median_ms","peak_median_KiB","python_version"])
    result.writerows(measure(n) for n in (0, 32, 128, 512))

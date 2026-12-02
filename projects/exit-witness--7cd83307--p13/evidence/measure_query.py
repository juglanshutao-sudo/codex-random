"""Measure construction + one neighboring-target query on the reviewer's chain family."""
import argparse
import csv
import gc
import importlib.util
import statistics
import sys
import time
import tracemalloc
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("implementation", type=Path, help="path to exit_witness.py at chosen revision")
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("implementation", args.implementation)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["nodes", "runs", "median_ms_without_tracer", "peak_traced_bytes"])
    for size in (100, 250, 500):
        graph = {"entry": "0", "blocks": {str(i): [str(i+1)] if i+1 < size else []
                                          for i in range(size)}}

        def query():
            result = module.Analysis(*module.read_cfg(graph)).explain("0", "1")
            assert result["successors"][0]["witness"]["path"] == ["1"]

        times = []
        for _ in range(5):
            gc.collect()
            start = time.perf_counter()
            query()
            times.append(1000 * (time.perf_counter() - start))
        gc.collect()
        tracemalloc.start()
        query()
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        writer.writerow([size, len(times), f"{statistics.median(times):.3f}", peak])


if __name__ == "__main__":
    main()

"""Measure traced Python allocations and serialized bytes on a fixed sparse workload."""
import gc
import json
import platform
import tracemalloc

from samledger import audit


def stream(n):
    # Adjacent single-base records in reverse order plus a distant coordinate.
    yield "@SQ\tSN:tile\tLN:2000000000"
    for pos in range(n, 0, -1):
        yield f"toy{pos}\t0\ttile\t{pos}\t60\t1M\t*\t0\t0\tN\t*"
    yield "far\t0\ttile\t2000000000\t0\t1M\t*\t0\t0\tN\t*"


def measure(n, compact):
    gc.collect()
    tracemalloc.start()
    report = audit(stream(n), compact=compact)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    expected = [[0,n,1],[1999999999,2000000000,1]]
    assert report["coverage"] == {"tile": expected}
    assert report["counts"]["included"] == n+1
    return {"compact": compact, "records": n+1, "traced_peak_bytes": peak,
            "json_bytes_compact_separators": len(json.dumps(report, separators=(",",":")).encode()),
            "runs": expected}


if __name__ == "__main__":
    print(json.dumps({"runtime":platform.python_version(), "results":[measure(12000, mode)
                      for mode in (False, True)]}, indent=2))

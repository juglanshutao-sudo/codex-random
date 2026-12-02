"""Small buffered-filesystem benchmark. Each append does a full verified replay."""
import json
from pathlib import Path
import platform
import statistics
import tempfile
import time

import kiln


def clock(call):
    start = time.perf_counter()
    result = call()
    return round(1000 * (time.perf_counter() - start), 3), result


def once(path):
    state = {}
    def workload():
        for batch in range(100):
            ops = []
            for step in range(8):
                key = "bin-" + str((batch * 8 + step) % 37)
                value = f"lot {batch}-{step}"
                state[key] = value
                ops.append(["set", key, value])
            kiln.append(path, ops)
    append_ms, _ = clock(workload)
    replay_ms, before = clock(lambda: kiln.inspect(path))
    compact_ms, sizes = clock(lambda: kiln.compact(path))
    after_ms, after = clock(lambda: kiln.inspect(path))
    if not (before.status == after.status == "clean" and before.state == after.state == state):
        raise AssertionError("benchmark replay mismatch")
    return dict(sizes, append_100_ms=append_ms, replay_before_ms=replay_ms,
                compact_ms=compact_ms, replay_after_ms=after_ms)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        rows = [once(Path(directory) / str(run)) for run in range(5)]
    print(json.dumps({"platform": platform.platform(), "python": platform.python_version(),
                      "batches_per_run": 100, "ops_per_batch": 8, "runs": rows,
                      "median": {k: statistics.median(r[k] for r in rows) for k in rows[0]}},
                     indent=2, sort_keys=True))

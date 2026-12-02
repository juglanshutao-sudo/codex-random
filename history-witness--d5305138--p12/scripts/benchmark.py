"""Frozen three-mode comparison; synthetic cases, not external tool benchmarks."""
from pathlib import Path
import csv
import json
import sys
import tracemalloc
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from history_witness.search import check, Limits
from history_witness.io import write_json
from make_examples import make


def fixtures():
    ops = [(f"w{i}", i, 10 + i, "write", {"value": 1}, None, "ok") for i in range(7)]
    ops.append(("impossible-read", 20, 21, "read", {}, 9, "ok"))
    yield "repeated-writes", make("cas-register", 0, ops)
    ops = [(f"w{i}", i, 10 + i, "write", {"key": str(i), "value": 1}, None, "ok") for i in range(7)]
    ops.append(("impossible-read", 20, 21, "read", {"key": "6"}, 9, "ok"))
    yield "independent-keys", make("keyed-register", {str(i): 0 for i in range(7)}, ops)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, h in fixtures():
        h.write(out / f"bench-{name}.jsonl")
        for mode, memo, partition in (("plain_dfs", False, "off"), ("memo_dfs", True, "off"),
                                      ("memo_components", True, "auto")):
            tracemalloc.start()
            result = check(h, Limits(200000, 1000000, 30), memo, partition)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            rows.append({"fixture": name, "operations": len(h.operations), "mode": mode,
                         "status": result["status"], **result["stats"], "peak_traced_bytes": peak,
                         "partitions": len(result["partition"]["groups"]), "history_sha256": h.digest})
            print(json.dumps(rows[-1], sort_keys=True))
    with (out / "benchmark.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(out / "benchmark.json", {"protocol": "docs/design.md", "limits": {"states": 200000, "steps": 1000000, "seconds": 30},
        "measurement": "one process; tracemalloc includes checker data allocations, not interpreter RSS; wall times not stable across hosts",
        "rows": rows})


if __name__ == "__main__":
    main()

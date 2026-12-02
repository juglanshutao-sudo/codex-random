"""Replay the same hot-key workload with different merge fan-ins."""
import argparse
import hashlib
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from strata import Store, encoded


def one_workload(seed):
    rng = random.Random(seed)
    keys = [f"key-{k:02}" for k in range(34)]
    weights = [8] * 5 + [1] * 29
    for n in range(150):
        key = rng.choices(keys, weights)[0]
        if n % 5:
            yield {"op": "put", "key": key, "value": f"v{n:03}"}
        else:
            yield {"op": "delete", "key": key}
        yield {"op": "get", "key": rng.choice(keys)}
        if n % 11 == 0:
            a, b = sorted(rng.sample(keys, 2))
            yield {"op": "scan", "start": a, "end": b}
    yield {"op": "flush"}
    yield {"op": "scan"}


def expected(ops):
    oracle = {}
    result = []
    for op in ops:
        kind = op["op"]
        if kind == "put":
            oracle[op["key"]] = op["value"]
        elif kind == "delete":
            oracle.pop(op["key"], None)
        elif kind == "get":
            result.append(oracle.get(op["key"]))
        elif kind == "scan":
            result.append([[k, oracle[k]] for k in sorted(oracle)
                           if op.get("start", "") <= k and ("end" not in op or k < op["end"])])
    return result


def compare(seed, fans):
    ops = list(one_workload(seed))
    oracle = expected(ops)
    treatments = []
    with TemporaryDirectory() as tmp:
        for i, fan in enumerate(fans):
            path = Path(tmp) / f"db-{i}"
            with Store(path, flush_keys=4, fan_in=fan) as s:
                observed = []
                for op in ops:
                    answer = s.apply(op)
                    if op["op"] in {"get", "scan"}:
                        observed.append(answer)
                if observed != oracle:
                    raise RuntimeError(f"oracle mismatch for fan-in {fan}")
                treatments.append({"fan_in": fan, "active_runs": len(s.state["runs"]),
                                   "query_sha256": hashlib.sha256(encoded(observed)).hexdigest(),
                                   "metrics": s.metrics})
            with Store(path) as s:
                if s.apply({"op": "scan"}) != oracle[-1]:
                    raise RuntimeError("reopen mismatch")
    return {"seed": seed, "ops": len(ops), "queries": len(oracle), "flush_keys": 4,
            "trace_sha256": hashlib.sha256(encoded(ops)).hexdigest(), "runs": treatments}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=221)
    parser.add_argument("--fan-in", type=int, nargs="+", default=[2, 6])
    parser.add_argument("--write-trace", type=Path)
    args = parser.parse_args()
    if args.write_trace:
        with args.write_trace.open("x", encoding="utf-8") as out:
            for item in one_workload(args.seed):
                print(json.dumps(item), file=out)
    print(json.dumps(compare(args.seed, args.fan_in), indent=2))

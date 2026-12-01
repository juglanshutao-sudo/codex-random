"""Compare sparse seeks and linear reads on byte-identical tables."""
import argparse
import hashlib
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from strata import Store, encoded


def label(i):
    return f"k{i:04d}"


def value(i):
    return ("山-\n" if i % 3 == 0 else "x") * (1 + i % 19)


def fixture(path):
    oracle = {}
    with Store(path, flush_keys=1024, fan_in=8) as s:
        for i in range(512):
            k = label(i)
            oracle[k] = value(i)
            s.apply({"op": "put", "key": k, "value": oracle[k]})
        s.apply({"op": "flush"})
        for i in range(0, 512, 2):
            k = label(i)
            if i % 8 == 0:
                del oracle[k]
                s.apply({"op": "delete", "key": k})
            else:
                oracle[k] = value(513 - i)
                s.apply({"op": "put", "key": k, "value": oracle[k]})
        s.apply({"op": "flush"})
        oracle["zz"] = "pending"
        s.apply({"op": "put", "key": "zz", "value": "pending"})
    return oracle


def query_groups(seed):
    rng = random.Random(seed)
    return {
        "uniform_point": [{"op": "get", "key": label(rng.randrange(512))} for _ in range(96)],
        "tail_point": [{"op": "get", "key": label(i)} for i in range(488, 512)],
        "inside_miss": [{"op": "get", "key": label(rng.randrange(510)) + "!"} for _ in range(48)],
        "narrow_scan": [{"op": "scan", "start": label(i), "end": label(i + 3)}
                        for i in range(3, 510, 9)],
        "full_scan_control": [{"op": "scan"}],
    }


def answers_for(ops, oracle):
    out = []
    for op in ops:
        if op["op"] == "get":
            out.append(oracle.get(op["key"]))
        else:
            out.append([[k, oracle[k]] for k in sorted(oracle)
                        if op.get("start", "") <= k and ("end" not in op or k < op["end"])])
    return out


def run(path, seed):
    oracle = fixture(path)
    groups = query_groups(seed)
    result = {"seed": seed, "manifest_bytes": (path / "MANIFEST").stat().st_size, "workloads": {}}
    with Store(path, audit_only=True) as s:
        result["run_sha256"] = [r["sha256"] for r in s.state["runs"]]
        result["anchor_count"] = sum(len(r["anchors"]) for r in s.state["runs"])
        result["anchor_field_bytes"] = sum(len(encoded(r)) - len(encoded({k: v for k, v in r.items()
                                                    if k != "anchors"})) for r in s.state["runs"])
    counters = ("lookup_probes", "scan_probes", "records_read", "query_bytes", "offset_seeks")
    for name, ops in groups.items():
        expected = answers_for(ops, oracle)
        rec = {"queries": len(ops), "answer_sha256": hashlib.sha256(encoded(expected)).hexdigest()}
        for mode in ("linear", "indexed"):
            with Store(path, audit_only=True, linear=(mode == "linear")) as s:
                answers = [s.apply(op) for op in ops]
                if answers != expected:
                    raise ValueError(f"{mode} disagrees with oracle on {name}")
                rec[mode] = {k: s.metrics[k] for k in counters}
        result["workloads"][name] = rec
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="keep the generated database in a new directory")
    args = parser.parse_args()
    if args.db:
        try:
            args.db.mkdir()
        except OSError as e:
            parser.error(str(e))
        result = run(args.db, 4021)
    else:
        with TemporaryDirectory() as tmp:
            result = run(Path(tmp) / "db", 4021)
    print(json.dumps(result, indent=2))

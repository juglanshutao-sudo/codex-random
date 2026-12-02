"""Measure counting and proof replay separately on three deterministic unit workloads."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter_ns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-dir", type=Path, default=Path(__file__).parent)
    parser.add_argument("--sizes", type=int, nargs="+", default=[300, 600, 1200])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if min(args.sizes) < 2 or args.repeats < 1:
        parser.error("sizes must be >=2 and repeats >=1")
    sys.path.insert(0, str(args.engine_dir.resolve()))
    from dimacs import parse
    from counter import count
    from replay import check
    measurements = []
    for n in args.sizes:
        chain = [(1,)] + [(-i, i+1) for i in range(1,n)]
        for family, clauses, expected in (
                ("independent", [(i,) for i in range(1,n+1)], 1),
                ("chain", chain, 1), ("chain_conflict", chain+[(-n,)], 0)):
            data = (f"p cnf {n} {len(clauses)}\n" +
                    "".join(" ".join(map(str, (*row, 0)))+"\n" for row in clauses)).encode()
            instance = parse(data)
            total, replay = [], []
            for run in range(args.repeats+1):
                gc.collect()
                start = perf_counter_ns()
                report = count(instance)
                middle = perf_counter_ns()
                result = check(instance, report)
                stop = perf_counter_ns()
                assert result["models"] == str(expected) and report["stats"]["decisions"] == 0
                if run:
                    total.append(round((middle-start)/1e6, 3))
                    replay.append(round((stop-middle)/1e6, 3))
            measurements.append(dict(family=family, variables=n, source_sha256=instance.sha256,
                                    models=expected, units=report["stats"]["units"], count_ms=total,
                                    check_ms=replay, median_count_ms=median(total),
                                    median_check_ms=median(replay)))
    digests = {name: hashlib.sha256((args.engine_dir/name).read_bytes()).hexdigest()
               for name in ("counter.py", "dimacs.py", "replay.py")}
    print(json.dumps(dict(python=platform.python_version(), platform=platform.platform(),
                          source=digests, measurements=measurements), indent=2))


if __name__ == "__main__":
    main()

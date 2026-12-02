"""Finite parallel net family with a silent loop. All logs and models here are synthetic."""
import argparse
import json
import platform
from time import perf_counter_ns

from model import Net
from search import align


def fixture(width, noise):
    pairs = [(f"in{i}", f"out{i}") for i in range(width)]
    transitions = [dict(id=f"t{i}", label=f"T{i}", pre={a: 1}, post={b: 1})
                   for i, (a, b) in enumerate(pairs)]
    loop = pairs[0][0]
    transitions.append(dict(id="silent-loop", label=None, pre={loop: 1}, post={loop: 1}))
    net = Net(dict(id="parallel-probe", places=[x for p in pairs for x in p],
                   initial={a: 1 for a, _ in pairs}, final={b: 1 for _, b in pairs},
                   costs=dict(sync=0, model=1, log=1, tau=0), transitions=transitions))
    labels = ["?"] * noise + [f"T{i}" for i in reversed(range(width))]
    return net, list(enumerate(labels, 1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timings", action="store_true", help="append three solver wall-clock samples (ns)")
    args = p.parse_args()
    rows = []
    for width in (1, 2, 4, 6):
        for noise in (0, 2, 4):
            net, events = fixture(width, noise)
            for limit in (16, 100000):
                samples = []
                for _ in range(3 if args.timings else 1):
                    start = perf_counter_ns()
                    r = align(net, "probe", events, limit)
                    samples.append(perf_counter_ns() - start)
                assert r["status"] in ("budget", "optimal")
                if r["status"] == "optimal":
                    assert r["cost"] == noise
                row = [width, noise, limit, r["status"], r.get("cost"), r["states_settled"], r["states_seen"]]
                rows.append(row + [samples] if args.timings else row)
    out = dict(columns=["width","noise","max_states","status","cost","settled","seen"], rows=rows)
    if args.timings:
        out["columns"].append("wall_ns")
        out["environment"] = [platform.python_version(), platform.machine(), platform.system()]
    print(json.dumps(out, indent=2))

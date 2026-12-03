"""Enumerate all read-failure subsets on one to five iterations."""
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.checker import verify
from src.format import assemble
from src.machine import run


def experiment():
    p = assemble((ROOT / "examples/mix-loop.asm").read_text())
    assert verify(p)["accepted"]
    cases = multihit = visits = 0
    for n in range(1, 6):
        for mask in itertools.product((False, True), repeat=n):
            selected = [i for i, fault in enumerate(mask, 1) if fault]
            choices = "1" * (n - 1) + "0"
            r = run(p, choices, {("read", i): "IO" for i in selected}, 100)
            actual = [s["attempt"] for s in r["selectors"] if s["outcome"] == "hit"]
            assert (r["status"], r["releases"], r["live"], actual) == ("returned", {1: 1}, {}, selected)
            pcs = [t["pc"] for t in r["trace"]]
            read_pc = next(i for i, ins in enumerate(p.code) if ins[0] == "read")
            assert pcs.count(read_pc) == n
            print(json.dumps({"iterations": n, "choices": choices, "injected": selected, "hits": actual,
                              "pc_trace": pcs, "releases": r["releases"]}, separators=(",", ":")))
            cases += 1
            visits += n
            multihit += int(len(selected) >= 2)
    print(json.dumps({"schedules": cases, "schedules_with_multiple_failures": multihit,
                      "read_attempts": visits, "all_balanced": True}), file=sys.stderr)


if __name__ == "__main__":
    experiment()

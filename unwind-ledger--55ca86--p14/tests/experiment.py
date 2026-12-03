"""Exhaust every input of a small acyclic program family; emit raw outcomes."""
import itertools
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.format import assemble
from src.checker import verify
from src.machine import run


def program(mode, fork, normal, cleanup):
    variants = {"identity": "", "move-back": "move a b\nmove b a",
                "replace": "close a\nopen a", "move-away": "move a b"}
    return f""".extern ship {mode} Full Busy
slot a
slot b
open a
coin
branch changed
jump work
changed:
{variants[fork]}
work:
call ship a
finish_work:
{normal}
ret
rescue:
drop
{cleanup}
ret
.catch work finish_work Full rescue
.catch work finish_work Busy rescue
"""


def experiment():
    variants = ("identity", "move-back", "replace", "move-away")
    actions = ("", "close a", "close b")
    counts = {"programs": 0, "accepted": 0, "executions": 0, "unsafe_accepted": 0,
              "safe_rejected": 0, "faults": 0}
    for mode, fork, normal, cleanup in itertools.product(("borrow", "consume"), variants, actions, actions):
        p = assemble(program(mode, fork, normal, cleanup))
        checked = verify(p)
        safe = True
        outcomes = []
        for coin, effect in itertools.product(("0", "1"), ("ok", "Full", "Busy")):
            failures = {} if effect == "ok" else {("ship", 1): effect}
            execution = run(p, coin, failures, 50)
            assert execution["status"] != "step-limit"
            balanced = (execution["status"] == "returned" and not execution["live"] and
                        all(n == 1 for n in execution["releases"].values()))
            safe &= balanced
            counts["faults"] += int(not balanced)
            counts["executions"] += 1
            outcomes.append([coin, effect, execution["status"], execution["reason"], execution["releases"]])
        counts["programs"] += 1
        counts["accepted"] += int(checked["accepted"])
        counts["unsafe_accepted"] += int(checked["accepted"] and not safe)
        counts["safe_rejected"] += int(not checked["accepted"] and safe)
        print(json.dumps({"parameters": [mode, fork, normal, cleanup], "verified": checked["accepted"],
                          "code": checked.get("diagnostic", {}).get("code"), "runs": outcomes},
                         separators=(",", ":")))
    print(json.dumps(counts), file=sys.stderr)
    assert counts["unsafe_accepted"] == 0 and counts["accepted"] > 0 and counts["faults"] > 0


if __name__ == "__main__":
    experiment()

"""Replay identical prefixes for the two cancellation policies, followed by FIFO drain."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import Model
from simulate import read
from warp import Engine


def compare():
    model = Model(read(ROOT / "examples/settlement.json"))
    base = read(ROOT / "examples/queued.json")
    additions = [
        ("wire", []),
        ("ready", [["deliver", "+quote/0"]]),
        ("processed/child-in-flight", [["deliver", "+quote/0"], ["run", "clearing"]]),
        ("processed/both", [["deliver", "+quote/0"], ["run", "clearing"],
                            ["deliver", "+quote/0/0"], ["run", "ledger"]]),
    ]
    rows = []
    for name, extra in additions:
        prefix = base[:4] + extra + base[4:]
        if name == "processed/child-in-flight":
            # Deliver the parent's anti before FIFO can move its child's positive.
            prefix.append(["deliver", "-quote/0"])
        for mode in ("messages", "direct"):
            r = Engine(model, mode).finish(prefix)
            assert r["match"]
            trace = r["trace"]
            c = Counter(row["action"] for row in trace)
            rows.append({"position": name, "policy": mode, "deliveries": c["deliver+"] + c["deliver-"],
                         "anti_sent": c["send-"], "direct": [x["location"] for x in trace if x["action"] == "direct-cancel"],
                         "undo": c["undo"], "commits": len(r["optimistic"]["events"]),
                         "match": r["match"], "state": r["optimistic"]["state"]})
    return rows


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))

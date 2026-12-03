"""Rebuild the two-shift paper handoff in a fresh temporary SQLite ledger."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from desk import ROOT, page
from ledger import Ledger


def replay(db_path):
    ledger = Ledger(db_path, ROOT/"layout.json")
    events = []
    def event(token, *args):
        outcome = ledger.event(token, *args)
        events.append([token, outcome])

    def reopen():
        # Fresh OS process opens the SQLite file as its only source of state.
        raw = subprocess.check_output([sys.executable, "-B", str(ROOT/"desk.py"), "--db", str(db_path), "--export", "json"])
        return json.loads(raw)

    def facts(state):
        return {c["id"]: [c["face"], c["track"], c["ready"]] for c in state["layout"]["cars"]}

    event("班1", "open", 1, 0)
    plan = ledger.state()["run"]
    assert plan["lengths"] == [82, 42, 0] and len(plan["refused"]) == 3
    event("取1", "pick", 1, 0, "SL 4102")
    event("取2", "pick", 1, 0, "CP 8027")
    event("行1", "next", 1, 0)
    event("送1", "drop", 1, 1, "SL 4102")
    assert facts(ledger.state())["SL 4102"][0] == 1
    event("结1", "close", 1, 1)
    first = reopen()
    assert facts(first)["SL 4102"] == [2, "谷仓装卸台", 3]
    assert facts(first)["CP 8027"] == [4, None, 1]
    ledger = Ledger(db_path, ROOT/"layout.json")
    event("结1", "close", 1, 1)
    event("班2", "open", 2, 0, "", 1)
    assert any("装卸留置" in r[2] for r in ledger.state()["run"]["refused"])
    event("行2", "next", 2, 0)
    event("送2", "drop", 2, 1, "CP 8027")
    event("送2", "drop", 2, 1, "CP 8027")
    event("结2", "close", 2, 1)
    event("结2", "close", 2, 1)
    second = reopen()
    assert facts(second)["CP 8027"] == [1, "海港码头", 3]
    assert facts(second)["GT 522"] == [1, "松岭编组线", 1]
    event("班3", "open", 3, 0, "", -1)
    assert [0,"pick","CP 8027","海港码头","空车",1] in ledger.state()["run"]["jobs"]
    return dict(events=events, plan=plan, after_first=facts(first), after_second=facts(second),
                next_jobs=ledger.state()["run"]["jobs"]), second


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="输出证据与离线班单的目录")
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        report, snapshot = replay(Path(tmp)/"test.sqlite")
    data = json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out/"replay.json").write_text(data)
        (args.out/"handoff.html").write_text(page(snapshot, static=True))
    print(data)

#!/usr/bin/env python3
"""Settle Sheet • exact shared-trip receipts, refunds and repayments."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from audit import check
from ledger import read_json, require, tally

def save_new(path, data):
    """Publish an entire fresh report atomically; preserve any existing file."""
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2,sort_keys=True)+"\n",encoding="utf-8")
        os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def display(value,digits):
    sign = "-" if value < 0 else ""
    n = abs(value)
    if digits == 0:
        return f"{sign}{n}"
    unit = 10 ** digits
    return f"{sign}{n//unit}.{n%unit:0{digits}d}"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command",required=True)
    build = cmds.add_parser("settle",help="compute balances and proposed transfers")
    build.add_argument("ledger")
    build.add_argument("--method", choices=("auto","exact","greedy"),default="auto",
                       help="auto finds a minimum for up to 16 nonzero balances (default); greedy uses a direct pass")
    build.add_argument("--out",metavar="NEW_REPORT",help="also save a JSON audit report")
    explain = cmds.add_parser("statement",help="trace one participant's balance through the ledger")
    explain.add_argument("ledger")
    explain.add_argument("member")
    verify = cmds.add_parser("verify",help="validate a saved report against its original ledger")
    verify.add_argument("ledger")
    verify.add_argument("report")
    args = parser.parse_args()
    raw, digest = read_json(args.ledger)
    if args.command == "verify":
        report,_ = read_json(args.report)
        check(raw,digest,report)
        print(f"Verified {len(report['entries'])} events and {len(report['transfers'])} proposed transfers. All final balances replay to zero.")
        return
    report = tally(raw,digest,getattr(args,"method","greedy"))
    fmt = lambda n: display(n,raw["digits"])
    if args.command == "statement":
        p = args.member
        require(p in raw["members"],f"unknown member {p!r}")
        print(f"{raw['members'][p]} ({p}) / {raw['title']} / {raw['currency']}")
        running = 0
        for e in report["entries"]:
            if p not in e["delta"]:
                continue
            delta = e["delta"][p]
            running += delta
            kind = e["type"]
            if kind == "expense":
                details = f"paid {fmt(e['paid'].get(p,0))}, share {fmt(e['shares'].get(p,0))}"
            elif kind == "refund":
                details = f"received {fmt(e['received'].get(p,0))}, credit {fmt(e['shares'].get(p,0))} on {e['expense']}"
            else:
                details = f"{e['from']} to {e['to']} {fmt(e['amount'])}"
            print(f"{e['id']:14} {e['note']} | {details} | delta {fmt(delta)} | balance {fmt(running)}")
        print(f"Closing {fmt(running)} (positive receives, negative pays)")
        return
    if args.out:
        save_new(args.out,report)
    print(f"{raw['title']} / {raw['currency']} / {len(report['entries'])} entries")
    for p,n in report["balances"].items():
        print(f"  {p:12} {fmt(n):>12}   {raw['members'][p]}")
    info = report["plan"]
    count = len(report["transfers"])
    qualifier = "proved minimum" if info["proof"] != "none" else "minimum unproved"
    print(f"Proposed payments: {count} ({qualifier}; lower bound {info['lower_bound']}; {info['method']})")
    for t in report["transfers"]:
        print(f"  {t['from']} -> {t['to']}   {fmt(t['amount'])}")
    if not report["transfers"]:
        print("  Everyone is settled.")

if __name__ == "__main__":
    try:
        main()
    except (OSError,ValueError,RecursionError) as exc:
        print(f"settle-sheet: {exc}",file=sys.stderr)
        sys.exit(2)

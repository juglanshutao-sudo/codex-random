"""Share Ballot command-line interface."""
import argparse
import json
import sys
from pathlib import Path

from election import amount, load, read_election
from ledger import solve
from pabulib import read_pb
from verify import verify


def main():
    parser = argparse.ArgumentParser(description="Exact participatory-budgeting ledger")
    cmd = parser.add_subparsers(dest="command", required=True)
    for verb, helpmsg in [("run", "emit a JSON certificate"), ("verify", "check an existing certificate"),
                          ("replay", "print a checked round-by-round receipt")]:
        sub = cmd.add_parser(verb, help=helpmsg)
        sub.add_argument("election")
        if verb != "run":
            sub.add_argument("ledger")
    args = parser.parse_args()
    if Path(args.election).suffix.lower() == ".pb":
        with open(args.election, encoding="utf-8-sig", newline="") as stream:
            e = read_pb(stream)
    else:
        e = read_election(load(args.election))
    if args.command == "run":
        print(json.dumps(solve(e), ensure_ascii=False, indent=2))
        return
    ledger = load(args.ledger)
    verify(e, ledger)
    if args.command == "verify":
        print(f"OK · {len(ledger['rounds'])} rounds · {ledger['stop']['unspent']} unspent")
        return
    print(f"Budget {e.budget} · {len(e.voters)} ballots · equal initial share {e.budget / len(e.voters)}")
    before = {v: e.budget / len(e.voters) for v in e.voters}
    for i, step in enumerate(ledger["rounds"], 1):
        w = step["winner"]
        debits = ", ".join(f"{v}={d}" for v, d in step["payments"].items())
        print(f"{i}. {w} · cost {e.costs[w]} · cap {step['caps'][w]} · "
              f"effective votes {step['effective_votes'][w]} · tied {', '.join(step['tie'])}")
        for p, q in sorted(step["caps"].items()):
            if p == w:
                continue
            if q is None:
                gap = e.costs[p] - sum(before[v] for v in e.supporters[p])
                print(f"   {p}: supporters short by {gap}")
            else:
                print(f"   {p}: cap {q}, effective votes {step['effective_votes'][p]}")
        print(f"   paid {debits}")
        print("   balances " + ", ".join(f"{v}={step['after'][v]}" for v in e.voters))
        before = {v: amount(d) for v, d in step["after"].items()}
    stop = ledger["stop"]
    print(f"{stop['reason']} · remaining {stop['unspent']}")
    for p, d in sorted(stop["shortfall"].items()):
        print(f"   {p}: supporters short by {d}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"error: {exc}")

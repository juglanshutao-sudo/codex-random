"""Offline CLI for replay, policy comparison, and shareable timeline output."""
import argparse
import json
import sys
from pathlib import Path
from engine import replay


def load(path):
    def invalid_number(text):
        raise ValueError("non-finite JSON number: " + text)
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=invalid_number)


def summary(report):
    items = report["events"]
    state = items[-1]["state"] if items else report["initial"]
    c = state["counters"]
    wa = f"{c['wa']:.3f}" if c["wa"] is not None else "undefined"
    return (f"{report['policy']:6}  host={c['host']}  copied={c['copied']}  "
            f"physical={c['physical']}  WA={wa}  resets={c['resets']}  "
            f"refused={sum(not e['ok'] for e in items)}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    play = sub.add_parser("replay", help="play all operations, including subsequent operations after a refusal")
    play.add_argument("trace")
    play.add_argument("--policy", choices=["first", "greedy"], default="greedy")
    play.add_argument("--json", metavar="FILE", help="save full queue and physical snapshots")
    play.add_argument("--html", metavar="FILE", help="save standalone interactive replay")
    comp = sub.add_parser("compare", help="apply first and greedy to the same input")
    comp.add_argument("trace")
    args = p.parse_args()
    try:
        trace = load(args.trace)
        if args.cmd == "compare":
            for policy in ["first", "greedy"]:
                print(summary(replay(trace, policy)))
            return
        report = replay(trace, args.policy)
        for event in report["events"]:
            op = json.dumps(event["op"], ensure_ascii=False, separators=(",", ":"))
            detail = json.dumps(event.get("result", event.get("error")), ensure_ascii=False)
            status = "OK" if event["ok"] else "REFUSED"
            print(f"{event['step']:03} {status:7} {op}  {detail}")
        print(summary(report))
        if args.json:
            Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.html:
            template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
            data = json.dumps(report, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
            Path(args.html).write_text(template.replace("__TIMELINE_DATA__", data), encoding="utf-8")
    except (OSError, ValueError) as error:
        p.exit(2, f"zone: {error}\n")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Command-line interface to Region Step."""
import argparse
import json
from pathlib import Path
import sys

from scxml_model import parse_model
from region_engine import run


def human(report):
    for m in report["macros"]:
        print(f"#{m['index']} {m['external'] or '(startup)'}")
        for s in m["steps"]:
            desc = []
            for op in s["ops"]:
                verb = op["op"]
                if verb == "enqueue":
                    desc.append(f"+{op['event']}@{op['owner']}/{op['phase']}")
                else:
                    desc.append(f"{verb} {op.get('state', op.get('transition'))}")
            if s.get("blocked"):
                desc.append("budget exhausted before " + ", ".join(s["selected"]))
            print(f"  {s['kind']} {s['event'] or '·'} | " + (" → ".join(desc) or "(ignored)"))
            for c in s.get("conflicts", []):
                print(f"    {c['winner']} preempts {c['loser']} ({c['reason']}, shared {', '.join(c['shared_exit'])})")
        print("  leaves = " + ", ".join(m["after"]))
    print(f"{report['status']} | " + ", ".join(report["leaves"]))
    if report.get("error"):
        print(report["error"], file=sys.stderr)


def main(argv=None):
    p = argparse.ArgumentParser(description="Replay a synchronous control-only SCXML model.")
    p.add_argument("model", type=Path)
    stream = p.add_mutually_exclusive_group()
    stream.add_argument("--script", type=Path, help="UTF-8 JSON array of event names")
    stream.add_argument("--event", action="append", default=[], help="external event (repeatable)")
    p.add_argument("--json", action="store_true", help="print the complete machine-readable trace")
    p.add_argument("--limit", type=int, default=256, help="maximum taken transitions sets per macrostep")
    args = p.parse_args(argv)
    try:
        root = parse_model(args.model.read_bytes())
        events = args.event
        if args.script:
            events = json.loads(args.script.read_text(encoding="utf-8"))
            if not isinstance(events, list):
                raise ValueError("event script must be a JSON array")
        report = run(root, events, args.limit)
    except (OSError, ValueError) as e:
        if args.json:
            print(json.dumps({"schema": 1, "status": "error", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        human(report)
    return 3 if report["status"] == "limit" else 0


if __name__ == "__main__":
    sys.exit(main())

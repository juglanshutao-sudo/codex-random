"""Offline CLI for replay, policy comparison, and shareable timeline output."""
import argparse
import json
import math
import os
import tempfile
from pathlib import Path
from engine import replay, scan


def load(path):
    def invalid_number(text):
        raise ValueError("non-finite JSON number: " + text)
    def finite_float(text):
        value = float(text)
        if not math.isfinite(value):
            invalid_number(text)
        return value

    return json.loads(Path(path).read_text(encoding="utf-8"),
                      parse_constant=invalid_number, parse_float=finite_float)


def validate_paths(source, outputs):
    paths = [Path(source), *(Path(name) for name in outputs if name is not None)]
    for i, path in enumerate(paths):
        for other in paths[:i]:
            if path.resolve() == other.resolve() or (path.exists() and other.exists() and path.samefile(other)):
                raise ValueError(f"input/output paths overlap: {path} and {other}")
        if i and path.exists() and not path.is_file():
            raise ValueError(f"output must name a regular file: {path}")


def write_outputs(outputs):
    """Stage every requested output before publishing complete files."""
    staged = []
    try:
        for target, content in outputs:
            with tempfile.NamedTemporaryFile(mode="w", dir=Path(target).parent,
                                             encoding="utf-8", delete=False) as stream:
                staged.append((Path(stream.name), target))
                stream.write(content)
        for tmp, target in staged:
            os.replace(tmp, target)
    finally:
        for tmp, _ in staged:
            tmp.unlink(missing_ok=True)


def render(report):
    def view_state(state):
        zones = []
        for zone in state["zones"]:
            slots = [None if item is None else {"key": item["key"], "status": item["status"]}
                     for item in zone["slots"]]
            zones.append({**zone, "slots": slots})
        return {**state, "zones": zones}

    events = []
    for event in report["events"]:
        op = event["op"]
        detail = event.get("result", event.get("error"))
        # Browser Numbers cannot represent all integer payloads. Display text
        # serialized in Python; only bounded physical addresses need arithmetic.
        events.append({"kind": op.get("op") if isinstance(op, dict) else None,
                       "command": json.dumps(op, ensure_ascii=False, separators=(",", ":")),
                       "ok": event["ok"], "detail": json.dumps(detail, ensure_ascii=False),
                       "clean": detail if event["ok"] and "moves" in detail else None,
                       "state": view_state(event["state"])})
    view = {**report, "initial": view_state(report["initial"]), "events": events}
    data = json.dumps(view, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", chr(92) + "u003c")
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    return template.replace("__TIMELINE_DATA__", data)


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
    sweep = sub.add_parser("scan", help="replay every extra-zone count and locate its first failure")
    sweep.add_argument("trace")
    sweep.add_argument("--max-extra", type=int, required=True, metavar="N",
                       help="test every count from zero to N additional empty zones")
    sweep.add_argument("--policy", choices=["first", "greedy"], default="greedy")
    sweep.add_argument("--json", metavar="FILE", help="save per-geometry results and diagnostics")
    args = p.parse_args()
    try:
        trace = load(args.trace)
        if args.cmd == "scan":
            validate_paths(args.trace, [args.json])
            report = scan(trace, args.max_extra, args.policy)
            print(f"{args.policy} / {report['steps']} operations / fixed max_open={report['geometry']['max_open']}")
            for row in report["rows"]:
                fail = row["first_failure"]
                detail = "all operations accepted" if fail is None else (
                    f"first failure at step {fail['step']}: " + json.dumps(fail["reason"], ensure_ascii=False))
                print(f"+{row['extra']} zones={row['zones']} accepted={row['accepted']} "
                      f"refused={row['refused']} copied={row['counters']['copied']}  {detail}")
            minimum = report["minimum_passing_extra"]
            print("minimum passing extra zones: " + ("none in tested range" if minimum is None else str(minimum)))
            if args.json:
                write_outputs([(args.json, json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n")])
            return
        if args.cmd == "compare":
            for policy in ["first", "greedy"]:
                print(summary(replay(trace, policy)))
            return
        validate_paths(args.trace, [args.json, args.html])
        report = replay(trace, args.policy)
        for event in report["events"]:
            op = json.dumps(event["op"], ensure_ascii=False, separators=(",", ":"))
            detail = json.dumps(event.get("result", event.get("error")), ensure_ascii=False)
            status = "OK" if event["ok"] else "REFUSED"
            print(f"{event['step']:03} {status:7} {op}  {detail}")
        print(summary(report))
        outputs = []
        if args.json:
            outputs.append((args.json, json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n"))
        if args.html:
            outputs.append((args.html, render(report)))
        write_outputs(outputs)
    except (OSError, ValueError) as error:
        p.exit(2, f"zone: {error}\n")

if __name__ == "__main__":
    main()

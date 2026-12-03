"""Command-line trace recorder and verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from chamber import Chart, Machine, ModelError


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def record(data, events):
    if not isinstance(events, list):
        raise ModelError("events must be a JSON array of event names")
    machine = Machine(Chart(data))
    rows = [machine.start()]
    for index, event in enumerate(events, 1):
        try:
            rows.append(machine.step(event))
        except ModelError as exc:
            raise ModelError(f"event {index}: {exc}") from exc
    return dict(format="chamber-trace/1", model_sha256=hashlib.sha256(data).hexdigest(),
                events=events, rows=rows)


def describe(row, index):
    leaf = "/".join(row["active"])
    print(f'{index:02}  {row["event"] or "(start)"}  →  {leaf}')
    edge = row["transition"]
    if edge:
        print(f'    selected {edge["source"]} → {edge["target"] or "(no target)"}  |  domain {row["domain"] or "(none)"}')
    for action in row["steps"]:
        print("    " + " · ".join(action))


def replay(data, trace):
    if not isinstance(trace, dict) or trace.get("format") != "chamber-trace/1":
        raise ModelError("expected chamber-trace/1 recording")
    if trace.get("model_sha256") != hashlib.sha256(data).hexdigest():
        raise ModelError("model bytes differ from recording")
    fresh = record(data, trace.get("events"))
    saved = trace.get("rows")
    if not isinstance(saved, list) or len(saved) != len(fresh["rows"]):
        raise ModelError("recording row count differs")
    for i, (expected, observed) in enumerate(zip(saved, fresh["rows"])):
        if not isinstance(expected, dict):
            raise ModelError(f"row {i}: expected an object")
        if expected != observed:
            field = next((k for k, v in observed.items() if k not in expected or expected[k] != v), "extra fields")
            raise ModelError(f"row {i}, event {observed['event']!r}: mismatch in {field}")
    print(f"verified {len(saved)} rows; final {'/'.join(saved[-1]['active'])}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run a JSON event array against a chart")
    run.add_argument("model", type=Path)
    run.add_argument("events")
    run.add_argument("--json", action="store_true", help="write replayable JSON to stdout")
    verify = commands.add_parser("replay", help="recompute a recording and compare each row")
    verify.add_argument("model", type=Path)
    verify.add_argument("trace")
    args = parser.parse_args(argv)
    try:
        data = args.model.read_bytes()
        if args.command == "replay":
            replay(data, read_json(args.trace))
        else:
            result = record(data, read_json(args.events))
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                for index, row in enumerate(result["rows"]):
                    describe(row, index)
    except (OSError, ValueError) as exc:
        print(f"chamber: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

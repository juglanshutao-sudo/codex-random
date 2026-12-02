"""Trace Lantern. Check one finite run against a temporal contract."""
import argparse
import json
import sys
from pathlib import Path

from logic import ATOM, RESERVED, Evaluation, parse


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def load_trace(data):
    if not isinstance(data, list) or not data:
        raise ValueError("trace must be a nonempty JSON array of events")
    labels, events = [], []
    for i, row in enumerate(data):
        if not isinstance(row, dict) or set(row) - {"label", "holds"}:
            raise ValueError(f"event {i} accepts only 'label' and 'holds' fields")
        label = row.get("label", str(i))
        holds = row.get("holds")
        if not isinstance(label, str) or not isinstance(holds, list):
            raise ValueError(f"event {i} requires a 'holds' array and optional string 'label'")
        for prop in holds:
            if not isinstance(prop, str) or not ATOM.fullmatch(prop) or prop in RESERVED:
                raise ValueError(f"event {i} has invalid proposition {prop!r}")
        labels.append(label)
        events.append(frozenset(holds))
    return labels, events


def analyze(formula, data, at=0, node=None, proof=False, table=False):
    nodes, root = parse(formula)
    labels, events = load_trace(data)
    if not 0 <= at < len(events):
        raise ValueError(f"--at must be in 0..{len(events) - 1}")
    selected = root if node is None else node
    if not 0 <= selected < len(nodes):
        raise ValueError(f"--node must be in 0..{len(nodes) - 1}")
    evaluation = Evaluation(nodes, events)
    result = {
        "formula": formula, "root": root, "selected": selected,
        "positions": len(events), "at": at, "label": labels[at],
        "value": bool(evaluation.values[selected][at]),
        "subformulas": [{"id": i, "formula": n.text} for i, n in enumerate(nodes)],
    }
    steps = evaluation.proof(selected, at) if proof else [evaluation.explain(selected, at)]
    result["explanation"] = [dict(step, focus_label=labels[step["focus"]]) for step in steps]
    if table:
        result["table"] = [
            {"at": i, "label": label, "values": [bool(col[i]) for col in evaluation.values]}
            for i, label in enumerate(labels)]
    return result


def letter(value):
    return "T" if value else "F"


def quoted(label):
    return json.dumps(label, ensure_ascii=True)


def render(result):
    verdict = "PASS" if result["value"] else "FAIL"
    print(f"{verdict}  #{result['selected']} at {result['at']} {quoted(result['label'])}"
          f"  ({result['positions']} events)")
    print("Subformulas")
    for entry in result["subformulas"]:
        print(f"  #{entry['id']}  {entry['formula']}")
    print("Explanation")
    for step in result["explanation"]:
        print(f"  #{step['node']} @{step['at']} {letter(step['value'])}  {step['rule']}"
              f"  @{step['focus']} {quoted(step['focus_label'])}")
        for child in step["children"]:
            where = str(child["from"])
            if child["to"] != child["from"]:
                where += f"..{child['to']}"
            print(f"    requires #{child['node']} @{where} = {letter(child['value'])}")
    if "table" in result:
        print("Truth table (subformulas in ID order)")
        for row in result["table"]:
            bits = " ".join(map(letter, row["values"]))
            print(f"  {row['at']:>4}  {bits}  {quoted(row['label'])}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formula", help="formula in ! X F G U & | -> syntax")
    parser.add_argument("trace", help="JSON event array file, or - for stdin")
    parser.add_argument("--at", type=int, default=0, help="evaluation position (default 0)")
    parser.add_argument("--node", type=int, help="evaluate a subformula by its ID")
    parser.add_argument("--proof", action="store_true", help="expand all required child reasons")
    parser.add_argument("--table", action="store_true", help="emit all subformulas at all events")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.trace == "-" else Path(args.trace).read_text(encoding="utf-8")
        data = json.loads(raw, object_pairs_hook=unique_fields)
        result = analyze(args.formula, data, args.at, args.node, args.proof, args.table)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        render(result)
    return 0 if result["value"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

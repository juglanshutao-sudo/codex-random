"""User entry point to the Omega Marking Tree CLI."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from engine import analyze
from model import read_json, validate


def human(net, result):
    print("PLACES", " | ".join(net["places"]))
    complete = result["complete"]
    print("TREE", "complete" if complete else "partial (node budget)", f"• {len(result['nodes'])} nodes")
    for i, n in enumerate(result["nodes"]):
        incoming = "root" if i == 0 else f"#{n['parent']} --{n['via']}--> #{i}"
        print(f"  #{i:<4} {incoming}  {n['mark']}")
        if n["accelerations"]:
            print(f"        after firing {n['raw']}")
        for s in n["accelerations"]:
            labels = ", ".join(net["places"][j] for j in s["places"])
            print(f"        compare ancestor #{s['ancestor']} → ω in {labels}")
        if n["repeat"] is not None:
            print(f"        closes on #{n['repeat']}")
        if n["missing"]:
            print("        open transitions:", ", ".join(n["missing"]))
    print("TARGETS")
    for q in result["queries"]:
        at = "" if q["node"] is None else f" at #{q['node']}"
        print(f"  {q['target']}  {q['status']}{at}")
        witness = q["witness"]
        if witness is not None:
            print(f"    concrete {witness['trace']} → {witness['final']}")
        elif q["status"] == "covered":
            print("    symbolic proof only (no sampled trace)")
    print("BOUNDS")
    for p in result["places"]:
        note = ""
        if p["omega_node"] is not None:
            note = f" (first ω at #{p['omega_node']})"
        elif p["maximum"] is not None:
            note = f" (max {p['maximum']})"
        print(f"  {p['place']}  {p['status']}{note}")


def save(path, data):
    dest = Path(path)
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf8", dir=dest.parent, delete=False) as f:
            tmp = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        tmp.replace(dest)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description="Compute an ancestor-accelerated coverability tree of a weighted P/T net.")
    p.add_argument("model", help="JSON model and targets")
    p.add_argument("--nodes", type=int, default=10000, help="maximum tree nodes, including root (default 10000)")
    p.add_argument("--witness-states", type=int, default=2000, help="ordinary BFS state budget, 0 disables traces")
    p.add_argument("--export", metavar="FILE", help="save independent checker's JSON certificate")
    p.add_argument("--json", action="store_true", help="print the certificate as JSON")
    args = p.parse_args()
    try:
        net = read_json(args.model)
        validate(net)
        if args.export and Path(args.export).resolve() == Path(args.model).resolve():
            raise ValueError("choose an export file different from the input model")
        result = analyze(net, args.nodes, args.witness_states)
        if args.export:
            save(args.export, result)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            human(net, result)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

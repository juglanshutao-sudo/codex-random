"""Command-line workbook for locally nameless lambda calculus."""
import argparse
import json
from pathlib import Path
import sys

from lesson import address, explain
from calculus import MAX_SOURCE, MAX_STEPS, frames, free_names, parse, render

FORMAT = "binder-trace/1"


def record(source, strategy, budget):
    rows = []
    for number, (term, path, action) in enumerate(frames(source, strategy, budget)):
        rows.append({
            "step": number,
            "term": render(term),
            "indices": render(term, indices=True),
            "free": sorted(free_names(term)),
            "selected": address(path),
            "focus": render(term, highlight=path) if path is not None else None,
            "action": action,
        })
    return {"format": FORMAT, "source": source, "strategy": strategy,
            "budget": budget, "frames": rows, "status": rows[-1]["action"]}


def show(data, indices, only=None, *, explain_steps=False):
    print(f"source  {data['source'].strip()}")
    print(f"strategy {data['strategy']}  |  budget {data['budget']}")
    for row in data["frames"]:
        if only is not None and row["step"] != only:
            continue
        names = "{" + ", ".join(row["free"]) + "}" if row["free"] else "∅"
        print(f"[{row['step']}] {row['term']}    FV = {names}")
        if indices:
            print(f"    index  {row['indices']}")
        if row["selected"] is not None:
            label = "β" if row["action"] == "reduce" else "pending"
            print(f"    {label} @ {row['selected']}   {row['focus']}")
        if explain_steps:
            for line in explain(row):
                print("    " + line)
    if only is not None:
        row = data["frames"][only]
        print(f"frame {only}  |  {row['action']}  |  {only} β steps taken")
    print(f"complete trace  |  {data['status']}  |  {len(data['frames']) - 1} β steps")


def read_utf8(path, limit):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"file exceeds {limit} characters")
    return data


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate trace field {key!r}")
        result[key] = value
    return result


def replay(path):
    saved = json.loads(read_utf8(path, 96_000_000), object_pairs_hook=unique_fields)
    if not isinstance(saved, dict) or saved.get("format") != FORMAT:
        raise ValueError(f"expected {FORMAT} trace")
    if not isinstance(saved.get("source"), str):
        raise ValueError("trace source must be text")
    computed = record(saved["source"], saved.get("strategy"), saved.get("budget"))
    if json.dumps(saved, sort_keys=True) != json.dumps(computed, sort_keys=True):
        raise ValueError("trace differs from recomputation")
    return computed


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trace full beta reduction on open terms.")
    modes = parser.add_subparsers(dest="mode", required=True)
    tr = modes.add_parser("trace", help="reduce a named term")
    inp = tr.add_mutually_exclusive_group(required=True)
    inp.add_argument("term", nargs="?", help="quoted lambda term")
    inp.add_argument("--file", metavar="TERMFILE", help="UTF-8 text containing one term")
    tr.add_argument("--strategy", choices=("outer", "inner"), default="outer")
    tr.add_argument("--steps", type=int, default=12, help=f"beta budget, 0–{MAX_STEPS}")
    formats = tr.add_mutually_exclusive_group()
    formats.add_argument("--json", action="store_true", help="save a replayable UTF-8 JSON trace")
    formats.add_argument("--indices", action="store_true", help="show #bound and 'free forms")
    tr.add_argument("--explain", action="store_true", help="show substitution sites and index shifts")
    alpha = modes.add_parser("alpha", help="compare named terms up to binder renaming")
    alpha.add_argument("left")
    alpha.add_argument("right")
    rep = modes.add_parser("replay", help="check a saved trace and revisit its frames")
    rep.add_argument("path")
    rep.add_argument("--step", type=int, help="show one frame (0 is the input)")
    rep.add_argument("--indices", action="store_true")
    rep.add_argument("--explain", action="store_true", help="show substitution sites and index shifts")
    args = parser.parse_args(argv)
    try:
        if args.mode == "alpha":
            left, right = parse(args.left), parse(args.right)
            print(f"left   {render(left)}\nright  {render(right)}")
            same = left == right
            print("alpha_equivalent" if same else "alpha_different")
            return 0 if same else 1
        if args.mode == "trace":
            if args.json and args.explain:
                raise ValueError("use --explain on the text trace or on replay")
            source = read_utf8(args.file, MAX_SOURCE) if args.file else args.term
            data = record(source, args.strategy, args.steps)
            if args.json:
                json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
                print()
            else:
                show(data, args.indices, explain_steps=args.explain)
        else:
            data = replay(args.path)
            if args.step is not None and not 0 <= args.step < len(data["frames"]):
                raise ValueError(f"frame must be 0–{len(data['frames']) - 1}")
            show(data, args.indices, args.step, explain_steps=args.explain)
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"binder: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

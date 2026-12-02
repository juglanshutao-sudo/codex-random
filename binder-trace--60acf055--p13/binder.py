"""Command-line workbook for locally nameless lambda calculus."""
import argparse
import json
from pathlib import Path
import sys

from calculus import MAX_SOURCE, MAX_STEPS, frames, free_names, parse, render

FORMAT = "binder-trace/1"


def address(path):
    return None if path is None else ".".join(["root", *path])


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


def show(data, indices, only=None):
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
    print(f"{data['status']}  |  {len(data['frames']) - 1} β steps")


def read_utf8(path, limit):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"file exceeds {limit} characters")
    return data


def replay(path):
    saved = json.loads(read_utf8(path, 96_000_000))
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
    alpha = modes.add_parser("alpha", help="compare named terms up to binder renaming")
    alpha.add_argument("left")
    alpha.add_argument("right")
    rep = modes.add_parser("replay", help="check a saved trace and revisit its frames")
    rep.add_argument("path")
    rep.add_argument("--step", type=int, help="show one frame (0 is the input)")
    rep.add_argument("--indices", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.mode == "alpha":
            left, right = parse(args.left), parse(args.right)
            print(f"left   {render(left)}\nright  {render(right)}")
            same = left == right
            print("alpha_equivalent" if same else "alpha_different")
            return 0 if same else 1
        if args.mode == "trace":
            source = read_utf8(args.file, MAX_SOURCE) if args.file else args.term
            data = record(source, args.strategy, args.steps)
            if args.json:
                json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
                print()
            else:
                show(data, args.indices)
        else:
            data = replay(args.path)
            if args.step is not None and not 0 <= args.step < len(data["frames"]):
                raise ValueError(f"frame must be 0–{len(data['frames']) - 1}")
            show(data, args.indices, args.step)
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"binder: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

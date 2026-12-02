"""Command-line entry point for Margin Compass."""
import argparse
import json
from pathlib import Path
import sys

from .batch import prepare, release
from .estimate import MODEL
from .research import train, evaluate
from .workflow import inspect, export


def main():
    parser = argparse.ArgumentParser(description="Estimate printed-page skew and review the correction locally")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("train", "evaluate"):
        p = commands.add_parser(name)
        p.add_argument("--font-root", default="/usr/share/fonts/truetype")
        p.add_argument("--out", type=Path, required=True)
        if name == "evaluate":
            p.add_argument("--model", type=Path, default=MODEL)
    p = commands.add_parser("inspect", help="create a side-by-side preview and a review record")
    p.add_argument("source", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", type=Path, default=MODEL)
    p = commands.add_parser("export", help="render the full-resolution page from the reviewed source")
    p.add_argument("source", type=Path)
    p.add_argument("review", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reviewer", required=True)
    p.add_argument("--note")
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--accept", action="store_true")
    choice.add_argument("--angle", type=float, help="confirmed SOURCE skew in CCW degrees")
    p = commands.add_parser("queue", help="build per-page previews and a decision CSV")
    p.add_argument("sources", nargs="+", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", type=Path, default=MODEL)
    p = commands.add_parser("release", help="apply or resume a reviewed queue")
    p.add_argument("queue", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--decisions", type=Path, help="edited CSV; defaults to the queue's decisions.csv")
    a = parser.parse_args()
    try:
        if a.command == "train":
            result = train(a.out, a.font_root)
        elif a.command == "evaluate":
            result = evaluate(a.out, a.model, a.font_root)
        elif a.command == "inspect":
            result = inspect(a.source, a.out, a.model)
        elif a.command == "queue":
            result = prepare(a.sources, a.out, a.model)
        elif a.command == "release":
            result = release(a.queue, a.out, a.decisions)
        else:
            result = export(a.source, a.review, a.out, a.reviewer, a.angle, a.note)
        print(json.dumps(result, indent=2))
        if a.command == "release" and result["errors"]:
            sys.exit(1)
        if a.command == "queue" and result["reviewable"] != result["total"]:
            sys.exit(1)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"margin-compass: {exc}\n")


if __name__ == "__main__":
    main()

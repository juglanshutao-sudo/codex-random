#!/usr/bin/env python3
"""Learn a local kit from solo examples and export mix-aligned percussion stems."""
import argparse
import json
from pathlib import Path
import sys

from separator import export, fit, load_model, save_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    train = cmds.add_parser("train", help="fit one dictionary per solo subdirectory")
    train.add_argument("solo", type=Path)
    train.add_argument("model", type=Path, help="new .npz file")
    train.add_argument("--templates", type=int, default=3, metavar="COUNT")
    inspect = cmds.add_parser("inspect", help="validate and describe a saved model")
    inspect.add_argument("model", type=Path)
    split = cmds.add_parser("split", help="export time-aligned PCM WAVs and a measurement report")
    split.add_argument("model", type=Path)
    split.add_argument("mix", type=Path)
    split.add_argument("output", type=Path, help="new output directory")
    split.add_argument("--iterations", type=int, default=60)
    example = cmds.add_parser("demo", help="synthesize, train, split, and score a held-out kit and counterexample")
    example.add_argument("directory", type=Path, help="new session directory")
    args = parser.parse_args()
    try:
        if args.command == "train":
            model = fit(args.solo, args.templates)
            save_model(args.model, model)
            result = model.metadata()
        elif args.command == "inspect":
            result = load_model(args.model).metadata()
        elif args.command == "split":
            result = export(load_model(args.model), args.mix, args.output, args.iterations)
        else:
            from session import demo
            result = demo(args.directory)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"stem: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

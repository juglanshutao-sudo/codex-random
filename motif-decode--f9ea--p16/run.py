"""Train a rhythm model, audit held-out recordings, or identify a six-interval phrase."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from motif import evaluate, fit, predict, read_data

ROOT = Path(__file__).resolve().parent


def output(value, path=None):
    data = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if path is None:
        sys.stdout.write(data)
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as fp:
        tmp = Path(fp.name)
        try:
            fp.write(data)
            fp.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    train = commands.add_parser("train", help="fit and save a model from train rows only")
    train.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("evaluate", help="fit on train, score every test row")
    check.add_argument("--out", type=Path)
    for command in (train, check):
        command.add_argument("--data", type=Path, default=ROOT / "data/samples.csv")
    probe = commands.add_parser("predict", help="predict from an exported model")
    probe.add_argument("--model", type=Path, default=ROOT / "model.json")
    probe.add_argument("intervals", type=float, nargs="+", metavar="MS")
    args = parser.parse_args()
    try:
        if args.cmd == "predict":
            model = json.loads(args.model.read_text(encoding="utf-8"))
            output(predict(model, args.intervals))
        else:
            rows = read_data(args.data)
            if args.cmd == "train":
                output(fit(rows), args.out)
            else:
                output(evaluate(rows), args.out)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.exit(2, f"motif: {exc}\n")


if __name__ == "__main__":
    main()

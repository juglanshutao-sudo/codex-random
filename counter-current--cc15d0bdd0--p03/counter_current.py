"""重项逆流 · Counter Current"""
import argparse
import json
from pathlib import Path

from naming import run_naming
from orders import ORDERS, arrange, validate_bag
from study import EXAMPLES, digest, dump, evaluate, read, run_study


def parameters(slots, threshold):
    if type(slots) is not int or slots < 1 or type(threshold) is not int or threshold < 0:
        raise ValueError("slots must be a positive integer; threshold must be a nonnegative integer")


def main():
    parser = argparse.ArgumentParser(description="Compare order-sensitive heavy hitters using strict counts.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="arrange a JSON frequency map and compare sketches")
    run.add_argument("--bag", type=Path, default=EXAMPLES / "shoulder.json")
    run.add_argument("--order", choices=ORDERS, default="hot-first")
    run.add_argument("--seed", type=int, default=0)
    run.add_argument("--slots", type=int, default=8)
    run.add_argument("--threshold", type=int, default=160)
    replay = commands.add_parser("replay", help="evaluate an exported replay JSON")
    replay.add_argument("file", type=Path)
    for command in (run, replay):
        command.add_argument("--output", type=Path, help="write exact counts, bounds, verdicts and replay")
    study = commands.add_parser("study", help="reproduce the full paired and exhaustive experiments")
    study.add_argument("--out", type=Path, required=True)
    names = commands.add_parser("names", help="isolate naming effects with exhaustive bijections and controls")
    names.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "names":
            print(json.dumps(run_naming(args.out), indent=2))
            return
        if args.command == "study":
            print(json.dumps(run_study(args.out), indent=2))
            return
        if args.command == "run":
            slots, threshold = args.slots, args.threshold
            parameters(slots, threshold)
            events = list(arrange(validate_bag(read(args.bag)), args.order, args.seed))
        else:
            source = read(args.file)
            if not isinstance(source, dict):
                raise ValueError("expected a replay JSON object")
            payload = source.get("replay", source)
            if not isinstance(payload, dict):
                raise ValueError("replay must be an object with events, slots and threshold")
            events, slots, threshold = (payload[key] for key in ("events", "slots", "threshold"))
            parameters(slots, threshold)
            if not isinstance(events, list) or any(not isinstance(s, str) or not s for s in events):
                raise ValueError("events must be an array of nonempty strings")
            for fields in (source, payload) if source is not payload else (source,):
                if "stream_sha256" in fields:
                    expected = fields["stream_sha256"]
                    actual = digest(events)
                    if not isinstance(expected, str) or expected.lower() != actual:
                        raise ValueError(f"stream_sha256 mismatch: archived event sequence differs; computed {actual}")
        exact, results = evaluate(events, slots, threshold)
        truth = sorted(k for k, n in exact.items() if n > threshold)
        print(f"N={len(events)}  slots={slots}  strict count > {threshold}  exact IDs={len(exact)}")
        print("Exact heavy keys:", ", ".join(truth) or "∅")
        print(f"{'algorithm':<14} {'query':<10} {'TP':>3} {'FP':>3} {'FN':>3}  reported keys")
        for algorithm, result in results.items():
            for policy, report in result["reports"].items():
                tp, fp, fn = (report[s] for s in ("tp", "fp", "fn"))
                print(f"{algorithm:<14} {policy:<10} {len(tp):3} {len(fp):3} {len(fn):3}  "
                      + (", ".join(sorted(tp + fp)) or "∅"))
        if args.output:
            dump(args.output, dict(replay=dict(events=events, slots=slots, threshold=threshold),
                                   stream_sha256=digest(events), exact=dict(sorted(exact.items())),
                                   truth=truth, algorithms=results))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Input or output error: {error}\n")


if __name__ == "__main__":
    main()

"""Pattern Berth command line entry point."""
import argparse
import json
from pathlib import Path

from ablation import run_ablation
from packing import audit, replay, reserve_rate
from study import MIXES, ORDERS, run_study, scenario, write_trace


def read_case(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or any(not isinstance(data.get(k), list)
                                         for k in ("history", "stream")):
        raise ValueError('input must contain "history" and "stream" arrays')
    return data["history"], data["stream"]


def display(args):
    if args.input and any(v is not None for v in (args.seed, args.mix, args.order)):
        raise ValueError("--input and seeded scenario options are mutually exclusive")
    if args.start < 1 or args.limit < 1:
        raise ValueError("--start and --limit must be positive")
    if args.input:
        history, stream = read_case(args.input)
    else:
        history, stream = scenario(args.seed or 0, args.mix or "1/2", args.order or "random")
    frames = replay(history, stream)
    optimum = audit(history, stream, frames)
    first = next((f.step for f in frames if f.best_bin != f.reserve_bin), None)
    if frames and args.start > len(frames):
        raise ValueError(f"--start exceeds stream length {len(frames)}")
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as dest:
            write_trace(dest, frames)
    best = frames[-1].best_count if frames else 0
    reserved = frames[-1].reserve_count if frames else 0
    print(f"history {len(history)} | reserve fraction {reserve_rate(history)} | arrivals {len(frames)}")
    print(f"Best Fit={best} | reservations={reserved} | offline optimum={optimum}")
    print(f"first differing placement={first if first else 'none'}")
    print("step size | Best Fit: bin left total | Reserve: bin left total")
    for f in frames[args.start - 1:args.start - 1 + args.limit]:
        print(f"{f.step:4} {f.size:4} | {f.best_bin:8} {f.best_remaining:4} {f.best_count:5} |"
              f" {f.reserve_bin:6} {f.reserve_remaining:4} {f.reserve_count:5}")


def main():
    parser = argparse.ArgumentParser(description="Pattern Berth | 4/6 online packing experiment")
    subs = parser.add_subparsers(dest="command", required=True)
    experiment = subs.add_parser("study", help="rerun the 256 preregistered paired cases")
    experiment.add_argument("--out", required=True, type=Path, help="new result directory")
    control = subs.add_parser("ablate", help="compare history-derived rates with a fixed rate of one")
    control.add_argument("--out", required=True, type=Path, help="new result directory")
    demo = subs.add_parser("replay", help="inspect irreversible per-item allocations")
    demo.add_argument("--input", type=Path, help='JSON with "history" and "stream" arrays')
    demo.add_argument("--seed", type=int)
    demo.add_argument("--mix", choices=MIXES, help="large-item probability")
    demo.add_argument("--order", choices=ORDERS)
    demo.add_argument("--start", type=int, default=1, help="first displayed step, starting at 1")
    demo.add_argument("--limit", type=int, default=12, help="maximum displayed steps")
    demo.add_argument("--csv", type=Path, help="save all frames to a new CSV file")
    args = parser.parse_args()
    try:
        if args.command == "study":
            print(f"256 paired cases written to {run_study(args.out)}")
        elif args.command == "ablate":
            print(f"256 paired controls written to {run_ablation(args.out)}")
        else:
            display(args)
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()

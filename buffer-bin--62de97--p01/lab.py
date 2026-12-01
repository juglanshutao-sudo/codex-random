"""Run a trial, replay a certificate or reproduce the paired experiment."""
import argparse
import json
import sys
from pathlib import Path
from analysis import check_complement
from packing import certificate, optimum, verify
from study import FAMILIES, run, sample


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(required=True, dest="action")
    pack = subs.add_parser("pack", help="pack a JSON array of integer sizes")
    pack.add_argument("items", type=Path)
    one = subs.add_parser("replay", help="regenerate a named stream")
    one.add_argument("family", choices=FAMILIES)
    one.add_argument("seed", type=int)
    for cmd in (pack, one):
        cmd.add_argument("--batch", type=int, default=8)
    pack.add_argument("--capacity", type=int, default=100)
    pack.add_argument("--exact", action="store_true", help="include optimum for n ≤ 16")
    check = subs.add_parser("verify", help="check placements and policy against inventory")
    check.add_argument("file", type=Path)
    proof = subs.add_parser("verify-pairs", help="verify all JSONL optimal partitions against embedded items")
    proof.add_argument("file", type=Path)
    exp = subs.add_parser("study", help="write 720 trial records plus certificates")
    exp.add_argument("directory", type=Path)
    args = cli.parse_args()
    try:
        if args.action == "study":
            out = run(args.directory)
        elif args.action == "verify-pairs":
            count = 0
            with args.file.open() as f:
                for line in f:
                    check_complement(json.loads(line))
                    count += 1
            if count == 0:
                raise ValueError("empty proof file")
            out = dict(valid=True, verified_partitions=count)
        elif args.action == "verify":
            data = json.loads(args.file.read_text())
            out = dict(valid=True, bins=verify(data))
        else:
            items = sample(args.family, args.seed) if args.action == "replay" else json.loads(args.items.read_text())
            if not isinstance(items, list):
                raise ValueError("expected a JSON array of integer sizes")
            cap = getattr(args, "capacity", 100)
            out = certificate(items, cap, args.batch)
            if getattr(args, "exact", False):
                out["exact_optimum"] = optimum(items, cap)
        print(json.dumps(out, indent=2))
    except (ValueError, OSError) as error:
        cli.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()

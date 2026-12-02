#!/usr/bin/env python3
"""Convert WIF drafts to a traceable shop-floor packet."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile

from draft import DraftError, load
from floats import audit
from sheets import drawdown, pick_sheet


def ids(values):
    return " ".join(map(str, sorted(values)))


def convert(path, destination, mode, limit):
    d = load(path)
    if limit < 1:
        raise DraftError("--limit must be a positive number of crossings")
    if destination.exists() or destination.is_symlink():
        raise DraftError(f"output already exists: {destination}; choose a new directory")
    grid = [d.row(pick) for pick in range(1, len(d.raised) + 1)]
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".loom-", dir=destination.parent))
    try:
        with (staging / "picks.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["pick", "raised_shafts", "treadles_pressed", "wif_records"])
            for pick, up in enumerate(d.raised, 1):
                pedals = "n/a" if d.treadling is None else ids(d.treadling[pick - 1])
                w.writerow([pick, ids(up), pedals, d.trace_pick(pick)])
        with (staging / "floats.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["face", "yarn", "thread", "from_crossing", "to_crossing",
                        "length", "location"])
            stats = audit(grid, mode, limit, w)
        info = {"input": d.source, "input_sha256": d.fingerprint, "encoding": d.form,
                "source_shed": "rising" if d.rising else "sinking", "shafts": d.shafts,
                "ends": len(d.threading), "picks": len(d.raised), "audit": mode,
                "limit": limit, "float_stats": stats}
        (staging / "summary.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pick_sheet(staging / "pick-sheet.pdf", d, mode, limit)
        drawdown(staging / "drawdown.svg", grid)
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return info


def main():
    parser = argparse.ArgumentParser(description="Compile a WIF 1.1 paper pick sheet and float audit.")
    parser.add_argument("wif", type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--trace", nargs=2, type=int, metavar=("PICK", "END"),
                        help="print the source records and cloth face for one crossing")
    action.add_argument("--out", type=Path, help="new directory for the complete packet")
    parser.add_argument("--mode", choices=["finite", "repeat", "repeat-picks", "repeat-ends"], default="finite",
                        help="finite edges, tiled both ways, or repeat along one axis")
    parser.add_argument("--limit", type=int, default=3, help="report floats strictly longer than N (default 3)")
    args = parser.parse_args()
    try:
        if args.trace:
            print(json.dumps(load(args.wif).crossing(*args.trace), ensure_ascii=False, indent=2))
            return
        info = convert(args.wif, args.out, args.mode, args.limit)
    except (DraftError, OSError) as e:
        parser.exit(2, f"loom-lift: {e}\n")
    print(f"{info['encoding']} | {info['ends']} ends x {info['picks']} picks | {args.out}")
    for name, s in info["float_stats"].items():
        print(f"{name:11}  longest {str(s['maximum']):>9}   over limit {s['over_limit']}")


if __name__ == "__main__":
    main()

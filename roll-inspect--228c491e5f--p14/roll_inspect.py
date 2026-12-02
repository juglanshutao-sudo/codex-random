#!/usr/bin/env python3
"""Prepare a self-contained four-point fabric inspection packet."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import sys
from tempfile import mkdtemp

from grading import inspect
from report import build_report, fmt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Lot, rolls and measured width segments (JSON)")
    parser.add_argument("defects", type=Path, help="Observed flags (UTF-8 CSV)")
    parser.add_argument("--contract", type=Path, required=True, help="Selected buyer rules (JSON)")
    parser.add_argument("--compare", type=Path, help="Evaluate an alternative contract on the same flags")
    parser.add_argument("--out", type=Path, required=True, help="New inspection packet directory")
    opts = parser.parse_args(argv)
    temp = None
    try:
        data = inspect(opts.manifest, opts.defects, opts.contract, opts.compare)
        if opts.out.exists():
            raise ValueError(f"{opts.out} already exists; choose a new packet name")
        opts.out.parent.mkdir(parents=True, exist_ok=True)
        temp = Path(mkdtemp(prefix=".roll-inspect-",dir=opts.out.parent))
        (temp/"inspection.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
        (temp/"report.html").write_text(build_report(data),encoding="utf-8")
        temp.rename(opts.out)
    except (OSError,ValueError,csv.Error) as err:
        print(f"roll-inspect: {err}",file=sys.stderr)
        return 2
    finally:
        if temp and temp.exists():
            shutil.rmtree(temp)
    print(f'{data["lot"]} | {data["decision"]} | {data["points"]} pts / {fmt(data["area_yd2"])} yd² | {fmt(data["score_exact"],4)} pts/100 yd²')
    for r in data["rolls"]:
        print(f'  {r["id"]}: {r["decision"]} · {r["points"]} points · {fmt(r["score_exact"],4)} pts/100 yd²')
    if "comparison" in data:
        candidate = data["comparison"]["candidate"]
        print(f'  Comparison only: {candidate["decision"]} · {candidate["points"]} points · {fmt(candidate["score_exact"],4)} pts/100 yd²')
    print(opts.out/"report.html")
    return 0

if __name__ == "__main__":
    sys.exit(main())

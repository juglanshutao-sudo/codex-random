"""Recompute and inspect a saved CSV handoff against its three source snapshots."""
import argparse
import csv
import io
from itertools import zip_longest
from pathlib import Path
import sys

from sheet import FIELDS, POLICIES, handoff


def verify(eop, leaps, exposures, archived, policy):
    expected = io.StringIO(newline="")
    counts = handoff(eop, leaps, exposures, policy, expected)
    expected.seek(0)
    original = csv.DictReader(expected, strict=True)
    saved = csv.DictReader(archived, strict=True)
    if saved.fieldnames != FIELDS:
        raise ValueError("归档交接单表头或列序不一致")
    differences = 0
    for row_no, (left, right) in enumerate(zip_longest(original, saved), 2):
        if left is None or right is None:
            print(f"第 {row_no} 行：" + ("多出的记录" if left is None else "缺失的记录"))
            differences += 1
            continue
        if None in right or None in right.values():
            raise ValueError(f"归档交接单第 {row_no} 行列数错误")
        for key in FIELDS:
            if left[key] != right[key]:
                kind = "来源摘要" if key.endswith("_sha256") else "记录字段"
                print(f"{kind} 第 {row_no} 行 {key}：归档 {right[key]!r}，复算 {left[key]!r}")
                differences += 1
    print(f"复算 {sum(counts.values())} 行；差异 {differences}")
    return int(bool(differences))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("eop", "leaps", "exposures", "archived"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--policy", choices=POLICIES, default="observed")
    args = parser.parse_args()
    try:
        with args.archived.open(encoding="utf-8-sig", newline="") as saved:
            code = verify(args.eop.read_bytes(), args.leaps.read_bytes(),
                          args.exposures.read_bytes(), saved, args.policy)
    except (OSError, ValueError, csv.Error) as error:
        print(error, file=sys.stderr)
        code = 2
    raise SystemExit(code)

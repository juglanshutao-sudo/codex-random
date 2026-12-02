"""Replay a saved certificate using the case file and an ordered-draw oracle."""
import argparse
import json
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

from experiments import check_row, independent


def verify(case, row):
    ids = sorted(p["id"] for p in case["people"])
    assert row["ids"] == ids and row["seats"] == case["seats"]
    tags = {p["id"]: set(p["tags"]) for p in case["people"]}
    def allowed(members):
        for rule in case["quotas"]:
            group = [p for p in members if not set(rule["all"]).difference(tags[p])]
            if not rule["min"] <= len(group) <= rule["max"]:
                return False
        return True
    panels = [p for p in combinations(ids, case["seats"]) if allowed(p)]
    assert [list(p) for p in panels] == row["panels"]
    if not panels:
        assert row["status"] == "infeasible"
        return "全体候选委员会均违反至少一条配额，已复核。"
    assert row["status"] == "ok"
    check_row(case, row)
    b = row["budget"]
    assert type(b) is int and 1 <= b <= 64
    assert row["books"] == comb(len(panels)+b-1,b)
    assert row["uniform"]["weights"] == [1]*len(panels)
    assert row["structural_zero"] == [p for p in ids if all(p not in panel for panel in panels)]
    for method in ("uniform", "rounded", "repaired", "optimal"):
        data = row[method]
        assert data["support"] == sum(w > 0 for w in data["weights"])
        assert data["least"] == [p for p in ids if data["marginals"][p] == data["minimum"]]
    sequences = len(panels)**b
    if sequences <= 200_000:
        best = independent(panels, ids, b)
        assert Fraction(best, b) == Fraction(row["optimal"]["minimum"])
        return f"全部票重、约束与边际一致；另穷举 {sequences} 个有序票串，确认最优最低值。"
    return f"全部票重、约束与边际一致；{sequences} 个有序票串超限，此次仅验可行性与计数。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.exit(2, "请使用不带 -O 的 Python 运行校验。\n")
    try:
        print(verify(json.loads(args.case.read_text()), json.loads(args.certificate.read_text())))
    except (ValueError, OSError, KeyError, TypeError, AssertionError, IndexError) as error:
        parser.exit(1, f"票册或输入未通过校验。{error}\n")


if __name__ == "__main__":
    main()

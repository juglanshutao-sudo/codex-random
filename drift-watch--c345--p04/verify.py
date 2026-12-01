"""Recreate the complete experiment and compare native outputs with archived trials."""

import csv
import json
import math
import statistics
import sys
import tempfile
from itertools import zip_longest
from pathlib import Path

sys.dont_write_bytecode = True

from detectors import Scores, SLACK, WARMUP, WINDOW
from experiment import CHANGE, FIELDS, PRIMARY, first_outcome, measurements, restricted_wait, study, matched_budget, magnitude_verdict

BASE = Path(__file__).resolve().parent / "evidence"


def check_online_scores():
    """Independent batch definition of both scores, including warm-up and translation."""
    xs = list(measurements(8942, PRIMARY, 6))
    for values in (xs, [v + 128 for v in xs]):
        online = Scores()
        deviations = []
        for t, v in enumerate(values, 1):
            deviations.append(v - statistics.mean(values[:t]) - SLACK)
            got = online.update(v)
            if t <= WARMUP:
                assert got is None
                continue
            suffixes = [math.fsum(deviations[i:]) for i in range(t)]
            expected = (max(0, max(suffixes)),
                        statistics.mean(values[t - WINDOW:t]) - statistics.mean(values[:WARMUP]))
            assert all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(got, expected))
    for value in [math.inf, -math.inf, math.nan]:
        try:
            Scores().update(value)
        except ValueError:
            pass
        else:
            raise AssertionError("non-finite sample accepted")


def check_endpoints():
    for horizon in (12, 80):
        for offset, category, wait in [(-1, "early", None), (0, "hit", 1),
                                       (horizon - 1, "hit", horizon),
                                       (horizon, "late", horizon + 1)]:
            assert first_outcome(CHANGE + offset, horizon) == category
            if wait:
                assert restricted_wait(CHANGE + offset, horizon) == wait
        assert first_outcome(None, horizon) == "silent"
        assert restricted_wait(None, horizon) == horizon + 1


def main():
    check_online_scores()
    check_endpoints()
    assert matched_budget(5, 3, 100) and matched_budget(5, 7, 100)
    assert not matched_budget(3, 6, 100) and not matched_budget(2, 4, 100)
    assert "覆盖" in magnitude_verdict({"ci95": [1.32, 19.10]}, True)
    from recalibrate import examine
    with (BASE / "recalibration.csv").open() as stream:
        saved_blocks = list(csv.DictReader(stream))
    for block, expected in zip(examine(), saved_blocks, strict=True):
        assert {k:str(v) for k,v in block.items()} == expected
    print("通过 · 整数误报边界、点估计与幅度区间、六个独立校准块")
    print("通过 · 独立枚举后缀与移动均值核对、暖机、输入检查、脉冲和漏报边界")
    saved = json.loads((BASE / "summary.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="") as out:
        actual = study(saved["seed"], *saved["sizes"], out)
        for method in ("ph", "window"):
            assert math.isclose(actual["thresholds"][method], saved["thresholds"][method], abs_tol=1e-11)
        assert actual["groups"] == saved["groups"] and actual["decision"] == saved["decision"]
        assert actual["matched"] == saved["matched"]
        out.seek(0)
        with (BASE / "trials.csv").open(encoding="utf-8", newline="") as golden:
            count = 0
            for a, b in zip_longest(csv.DictReader(out), csv.DictReader(golden)):
                assert a is not None and b is not None
                for key in FIELDS:
                    if key.startswith("max_"):
                        assert math.isclose(float(a[key]), float(b[key]), abs_tol=1e-11), (a, b)
                    else:
                        assert a[key] == b[key], (a, b)
                count += 1
    print(f"通过 · 重跑核对 {count:,} 条轨迹的班次最大分数、首次报警和全部工况汇总")


if __name__ == "__main__":
    main()

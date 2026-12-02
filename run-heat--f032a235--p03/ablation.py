"""Rebuild seed-paired contrasts and the first cold/heat split on drift seed 100."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from engine import Store
from replay import FAMILIES, generate
from report import load_grid

CONTRASTS = (("overlap", "cold"), ("cold", "heat"), ("overlap", "heat"))


class Split(Exception):
    """Stop at a common decision point before either choice is applied."""


class ObserveChoices(Store):
    def features(self, candidate):
        run, parents, _ = candidate
        intervals = [(max(run.lo, p.lo), min(run.hi, p.hi)) for p in parents]
        misses = [k for k in self.window if k is not None]
        recent = sum(lo <= k <= hi for lo, hi in intervals for k in misses)
        return dict(id=run.ident, key_range=[run.lo, run.hi], intersections=intervals,
                    input_bytes=run.size + sum(p.size for p in parents),
                    uniform_keys=sum(hi-lo+1 for lo, hi in intervals), recent_misses=recent)

    def choose(self, level):
        self.policy = "cold"
        cold = super().choose(level)
        self.policy = "heat"
        heat = super().choose(level)
        if cold[0] is not heat[0]:
            a, b = self.features(cold), self.features(heat)
            if min(a["input_bytes"], b["input_bytes"]) <= self.credit:
                raise Split(dict(family="drift", seed=100, event=self.step, level=level,
                                 credit=self.credit, recent_gets=len(self.window),
                                 recent_misses=sum(k is not None for k in self.window), cold=a, heat=b))
        return heat


def witness():
    db = ObserveChoices()
    for i, (op, key, value) in enumerate(generate("drift", 100, 50000), 1):
        db.step = i
        if op == "GET":
            record, _ = db.lookup(key)
            db.window.append(key if record is None or record[1] is None else None)
        else:
            db.write(key, i, value)
        if i % 128 == 0:
            try:
                db.tick(16384)
            except Split as split:
                return split.args[0]
    raise ValueError("no divergent candidate")


def main(grid, dest):
    cells = load_grid(grid)
    rows = []
    summary = []
    for family in FAMILIES:
        for before, after in CONTRASTS:
            for metric in ("wa", "miss_p95"):
                values = []
                for seed in range(100, 120):
                    a = float(cells[family, seed, before][metric])
                    b = float(cells[family, seed, after][metric])
                    delta = b / a - 1
                    rows.append(dict(family=family, seed=seed, before=before, after=after,
                                     metric=metric, before_value=a, after_value=b, delta=delta))
                    values.append(delta)
                summary.append(f"| {family} | {before} → {after} | {metric} | {mean(values):+.2%} | "
                               f"{sum(x < 0 for x in values)} / {values.count(0)} / {sum(x > 0 for x in values)} |")
    with (dest / "ablation.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    event = witness()
    (dest / "decision.json").write_text(json.dumps(event, indent=2) + "\n")
    title = ["# 无过滤器网格的次要消融", "",
             "每个百分数为 20 个种子内相对变化的平均。方向按每个种子单独比较，同一个种子的两次回放共享操作和种子。", "",
             "| 负载 | 从基线到比较方案 | 指标 | 配对变化 | 成本下降 / 持平 / 上升 |",
             "| --- | --- | --- | ---: | ---: |"]
    (dest / "ablation.md").write_text("\n".join(title + summary) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path)
    parser.add_argument("dest", type=Path, help="existing output directory")
    args = parser.parse_args()
    main(args.grid, args.dest)

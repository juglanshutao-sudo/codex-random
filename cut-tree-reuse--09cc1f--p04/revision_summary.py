"""Summarize orientation counts and within-cell timing medians."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import median


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def orientation(rows):
    print("## 端点顺序与无向单见证\n")
    print("每行 192 格、4,224 次查询。F、R 是从正、逆端点开始。随机列使用同一固定种子，"
          "其后是理想均匀取一份瓶颈的命中次数期望。内部指仅非首尾瓶颈能够取证。\n")
    print("|容量与更新|单 F|单 R|无向抽样|均匀期望|全见证|仅内部|")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for regime, dr in product(("tie", "spread"), ("up", "down")):
        pick = [r for r in rows if (r["regime"],r["direction"]) == (regime,dr)]
        counts = [sum(int(r["hits"]) for r in pick if (r["method"], r["order"]) == k)
                  for k in [("single","forward"),("single","reverse"),("uniform","forward")]]
        all_rows = [r for r in pick if (r["method"],r["order"]) == ("all","forward")]
        exp = sum(Fraction(r["uniform_expectation"]) for r in all_rows)
        print(f"|{regime} / {dr}|" + "|".join(map(str,counts)) + f"|{float(exp):.2f}|"
              + f"{sum(int(r['hits']) for r in all_rows)}|{sum(int(r['interior_only']) for r in all_rows)}|")
    print("\n原矩阵每格每方法及方向各一次计时。下表为格间中位数，单位 ms，格内依次为暖 / 冷。\n")
    print("|批量|单 F|单 R|无向 F|无向 R|全 F|全 R|")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for size in ("1","16","all"):
        fields = [size]
        for method, order in product(("single","uniform","all"), ("forward","reverse")):
            picked = [r for r in rows if (r["size"],r["method"],r["order"]) == (size,method,order)]
            fields.append(" / ".join(f"{median(int(r[col]) for r in picked)/1e6:.3f}"
                                     for col in ("warm_ns","cold_ns")))
        print("|" + "|".join(fields) + "|")


def batch(rows):
    methods = ("direct","rebuild","all","memo","adaptive")
    group = defaultdict(lambda: defaultdict(list))
    for r in rows:
        key = tuple(r[k] for k in ("n","family","regime","seed","location","direction","workload"))
        group[key][r["method"]].append(r)
    costs = {}
    modes = {}
    for cell, results in group.items():
        assert set(results) == set(methods)
        costs[cell] = {m: {clock: median(int(r[clock]) for r in results[m])
                           for clock in ("warm_ns","cold_ns","warm_flows")} for m in methods}
        modes[cell] = results["adaptive"][0]["fallback_mode"]
    print("\n## 保留种子的批次决策实验\n")
    print("每格每方法三次，取格内中位数，再取下列格的中位数，单位 ms。每个时间单元格依次为暖 / 冷。"
          "末列为以格内中位数比较，自适应比完整重建快的暖 / 冷格数。\n")
    print("|节点|负载|格数|逐对|重建|全见证|仅缓存|自适应|快于重建|")
    print("|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for n, work in product(("9","16","36","64"), ("small","distinct","repeat")):
        cells = [c for c in group if c[0] == n and c[-1] == work]
        fields = [n,work,str(len(cells))]
        for m in methods:
            fields.append(" / ".join(f"{median(costs[c][m][clock] for c in cells)/1e6:.3f}"
                                     for clock in ("warm_ns","cold_ns")))
        fields.append(" / ".join(str(sum(costs[c]["adaptive"][k] < costs[c]["rebuild"][k]
                                         for c in cells)) for k in ("warm_ns","cold_ns")))
        print("|"+"|".join(fields)+"|")
    print("\n|实际回退选择|格数|自适应流合计|仅缓存流合计|全见证流合计|比仅缓存暖时间快的格数|")
    print("|---|---:|---:|---:|---:|---:|")
    for mode in ("none","flow","tree"):
        cells = [c for c in group if modes[c] == mode]
        values = [sum(costs[c][m]["warm_flows"] for c in cells) for m in ("adaptive","memo","all")]
        faster = sum(costs[c]["adaptive"]["warm_ns"] < costs[c]["memo"]["warm_ns"] for c in cells)
        print(f"|{mode}|{len(cells)}|"+"|".join(map(str,values))+f"|{faster}|")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("orientation", type=Path)
    parser.add_argument("batch", type=Path)
    opt = parser.parse_args()
    print("# 修订实验的配对结果\n")
    orientation(load(opt.orientation))
    batch(load(opt.batch))


if __name__ == "__main__":
    main()

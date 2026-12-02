"""Convert the row-level experiment into paired, reproducible summaries."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

METHODS = ("direct", "rebuild", "single", "all")
KEY = ("n", "family", "regime", "seed", "location", "direction", "size", "locality")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    opts = parser.parse_args()
    cells = defaultdict(dict)
    with opts.csv_file.open() as f:
        for raw in csv.DictReader(f):
            key = tuple(raw[col] for col in KEY)
            cells[key][raw["method"]] = {k: int(v) for k, v in raw.items()
                                         if k.endswith(("_ns", "_flows")) or k in ("hits", "queries")}
    assert all(set(c) == set(METHODS) for c in cells.values())
    print("# 配对实验汇总\n")
    print("命中率的分母为相应条件下的查询次数，同一端点对可能出现在多个工作负载。")
    print("一格代表同图同更新同查询的四种算法，时间含所输出切面的定位。\n")
    print("|容量和更新|格数|查询次数|单见证命中|多见证命中|严格增益格数|")
    print("|---|---:|---:|---:|---:|---:|")
    for regime in ("tie", "spread"):
        for direction in ("up", "down"):
            group = [c for k, c in cells.items() if k[2] == regime and k[5] == direction]
            total = sum(c["all"]["queries"] for c in group)
            hits = [sum(c[m]["hits"] for c in group) for m in ("single", "all")]
            strict = sum(c["all"]["hits"] > c["single"]["hits"] for c in group)
            print(f"|{regime} / {direction}|{len(group)}|{total}|"
                  f"{hits[0]} ({hits[0]/total:.1%})|{hits[1]} ({hits[1]/total:.1%})|{strict}|")
    print("\n|16 对查询的取法|查询次数|单见证命中|多见证命中|")
    print("|---|---:|---:|---:|")
    for loc in ("near", "uniform"):
        group = [c for k, c in cells.items() if k[6:] == ("16", loc)]
        total = sum(c["all"]["queries"] for c in group)
        print(f"|{loc}|{total}|" + "|".join(
            f"{sum(c[m]['hits'] for c in group)/total:.1%}" for m in ("single", "all")) + "|")
    print("\n各格实测的端到端时间中位数，单位 ms。每个方法单元格依次为热 / 冷。")
    print("后两列给出多见证比完整重建更快的实际配对格数，以及热流调用少于重建的格数。\n")
    print("|n|查询|格数|逐对|重建|单见证|多见证|热时间胜 / 冷时间胜|热流调用更少|")
    print("|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for n, size in [(n, s) for n in ("9", "16") for s in ("1", "16", "all")] + [("64", "16")]:
        group = [c for k, c in cells.items() if k[0] == n and k[6] == size]
        fields = [n, size, str(len(group))]
        for m in METHODS:
            fields.append(" / ".join(f"{median(c[m][clock] for c in group)/1e6:.3f}"
                                     for clock in ("warm_ns", "cold_ns")))
        wins = [sum(c["all"][clock] < c["rebuild"][clock] for c in group)
                for clock in ("warm_ns", "cold_ns", "warm_flows")]
        fields.extend([f"{wins[0]} / {wins[1]}", str(wins[2])])
        print("|" + "|".join(fields) + "|")
    print("\n**可复现样本**（字段顺序为 n、图族、容量、种子、位置、方向、批量、局部性）\n")
    for name, pred in [
        ("严格多命中", lambda c: c["all"]["hits"] > c["single"]["hits"]),
        ("整批需要回退", lambda c: c["all"]["queries"] >= 16 and c["all"]["hits"] == 0),
        ("多见证冷启动慢于重建", lambda c: c["all"]["queries"] >= 16
         and c["all"]["cold_ns"] > c["rebuild"]["cold_ns"])]:
        for key, c in cells.items():
            if pred(c):
                print(f"* {name}　{' / '.join(key)}。单见证和多见证各命中 "
                      f"{c['single']['hits']}、{c['all']['hits']} / {c['all']['queries']}。"
                      f"多见证、重建冷启动各 {c['all']['cold_ns']/1e6:.3f}、"
                      f"{c['rebuild']['cold_ns']/1e6:.3f} ms。")
                break


if __name__ == "__main__":
    main()

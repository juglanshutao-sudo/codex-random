#!/usr/bin/env python3
"""Analyze or generate aggregate age counts. Run 'python3 echo.py --help'."""
import argparse
from contextlib import contextmanager
import csv
from fractions import Fraction
import json
from pathlib import Path
import random
import tempfile

from demography import AGES, compare, simulate
from grid import run_grid


def csv_write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def write_table(path, tables):
    csv_write(path, ["year", "age", "count"],
              ([y, age, counts[age]] for y, counts in sorted(tables.items())
               for age in sorted(counts)))


def read_table(path):
    tables = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != ["year", "age", "count"]:
            raise ValueError("CSV 表头须为 year,age,count")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"第 {reader.line_num} 行列数不符")
            y, age, count = [int(row[key]) for key in reader.fieldnames]
            if not (1 <= y <= 9999 and 0 <= age <= 250 and count >= 0):
                raise ValueError(f"第 {reader.line_num} 行年份、年龄或计数越界")
            table = tables.setdefault(y, {})
            if age in table:
                raise ValueError(f"重复单元格 {y}/{age}")
            table[age] = count
    if len(tables) != 2 or any(not set(AGES).issubset(t) for t in tables.values()):
        raise ValueError("须含两期，每期逐岁列全 23–62 岁，零值请显式填写")
    return tables


@contextmanager
def output_dir(path):
    if path.exists():
        raise ValueError(f"输出位置已存在，请选择新目录 {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
        dest = Path(scratch) / "result"
        dest.mkdir()
        yield dest
        dest.rename(path)


def export(dest, data):
    summary, ages, births = compare(data)
    write_table(dest / "observed.csv", data)
    cols = ["n1", "baseline1", "residual1", "n2", "baseline2", "residual2",
            "used_in_score"]
    csv_write(dest / "age.csv", ["age"] + cols, ages)
    csv_write(dest / "birth.csv", ["birth_year", "window_status", "age1", "age2"] + cols,
              births)
    dump(dest / "summary.json", summary)
    return summary


def experiment(dest):
    rows, first_match = [], {}
    people = []
    for rate, sampling in [("0.40", "census"), ("0.005", "census"), ("0.04", "half_sample")]:
        for gap in [1, 5]:
            observed = {}
            for alternative in (False, True):
                label = "cohort_locked" if alternative else "age_locked"
                true, data = simulate(2010, gap, 100, Fraction(rate), None, 0, alternative)
                observed[label] = data[2010]
                for seed in ([11, 29, 43, 67] if sampling == "half_sample" else [0]):
                    sample = data
                    if sampling == "half_sample":
                        rng = random.Random(seed)
                        sample = {year: {a: sum(rng.random() < .5 for _ in range(n))
                                         for a, n in counts.items()}
                                  for year, counts in data.items()}
                    case = f"{rate}-{sampling}-{gap}-{label}-{seed}"
                    for year, counts in sample.items():
                        for a, n in counts.items():
                            people.append([case, year, a, true[year][a], data[year][a], n])
                    s = compare(sample)[0]
                    first_w = s["whipple"]["2010"]["index"]
                    baseline = "age_locked" if first_w is not None and first_w > 105 else "ambiguous"
                    for method, pred in [("residual", s["diagnosis"]), ("first_whipple", baseline)]:
                        outcome = "unresolved" if pred == "ambiguous" else ("correct" if pred == label else "wrong")
                        rows.append([case, rate, sampling, gap, seed, label, method, pred, outcome,
                                     first_w, s["scores"]["age_distance"], s["scores"]["birth_distance"]])
            first_match[f"{rate}-{sampling}-{gap}"] = observed["cohort_locked"] == observed["age_locked"]
    csv_write(dest / "cases.csv", ["case", "rounding", "sampling", "gap", "seed", "truth",
              "method", "prediction", "outcome", "whipple1", "age_distance", "birth_distance"], rows)
    csv_write(dest / "raw.csv", ["case", "year", "age", "true_count", "reported_count", "observed_count"], people)
    totals = {}
    for row in rows:
        key = f"{row[2]} gap={row[3]} {row[6]}"
        counts = totals.setdefault(key, {"correct": 0, "wrong": 0, "unresolved": 0})
        counts[row[8]] += 1
    result = {"identical_first_complete_reports": first_match, "outcome_counts": totals}
    dump(dest / "outcomes.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description="年龄尾数的两种来历 • 两期普查残差对照")
    subs = parser.add_subparsers(dest="cmd", required=True)
    gen = subs.add_parser("simulate", help="合成封闭人口的两期普查及真值")
    gen.add_argument("--year", type=int, default=2010)
    gen.add_argument("--gap", type=int, default=1)
    gen.add_argument("--base", type=int, default=100)
    gen.add_argument("--rounding", default="0.40", help="各年龄按五取整的人口比例")
    gen.add_argument("--birth-year", type=int)
    gen.add_argument("--extra", type=int, default=0, help="单一队列增加的人口数")
    gen.add_argument("--matched", action="store_true", help="改用第一期完全相同的真实队列分布")
    inp = subs.add_parser("analyze", help="分析自己的两期逐岁汇总 CSV")
    inp.add_argument("csv", type=Path)
    exp = subs.add_parser("experiment", help="生成配对反例、采样实验和基线错判统计")
    grid = subs.add_parser("grid", help="对独立参数格点运行覆盖率、条件误判率与混合机制检验")
    for sub in (gen, inp, exp, grid):
        sub.add_argument("--out", required=True, type=Path, help="新的输出目录")
    args = parser.parse_args()
    try:
        with output_dir(args.out) as dest:
            if args.cmd == "grid":
                print(json.dumps(run_grid(dest), indent=2))
            elif args.cmd == "experiment":
                result = experiment(dest)
                print(json.dumps(result["outcome_counts"], indent=2))
            else:
                if args.cmd == "simulate":
                    fraction = Fraction(args.rounding)
                    truth, data = simulate(args.year, args.gap, args.base, fraction,
                                           args.birth_year, args.extra, args.matched)
                    write_table(dest / "truth.csv", truth)
                    dump(dest / "parameters.json", {k: v for k, v in vars(args).items() if k != "out"})
                else:
                    data = read_table(args.csv)
                s = export(dest, data)
                print(f'{s["years"]} {s["diagnosis"]} ({s["reason"]}), n={len(s["score_first_ages"])}')
    except (ValueError, ZeroDivisionError, OverflowError, OSError, csv.Error) as exc:
        parser.exit(2, f"错误：{exc}\n")


if __name__ == "__main__":
    main()

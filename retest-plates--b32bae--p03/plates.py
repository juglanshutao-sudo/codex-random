"""Exact two-round plate planning for synthetic OR-testable industrial parts."""
import argparse
import csv
import json
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from arrangements import read_batches, replay_distributions, restore_batches


def bounded_int(value, field, high):
    if type(value) is not int or not 1 <= value <= high:
        raise ValueError(f"{field} 需要 1 至 {high} 的整数")
    return value


def probability(value, field):
    # Read JSON decimals as strings in main(), so comparison to alpha is exact.
    if type(value) not in (str, int) or not re.fullmatch(r"(?:0|1)(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{field} 请输入 0 到 1 的十进制概率，最多六位小数")
    result = Fraction(value)
    if result > 1:
        raise ValueError(f"{field} 超过 1")
    return result


@dataclass(frozen=True)
class Setup:
    n: int
    capacity: int
    p: Fraction
    candidates: tuple
    limit: Fraction | None


def read_setup(obj):
    required = {"items", "wells_per_plate", "defect_probability", "group_sizes"}
    if not isinstance(obj, dict) or not required.issubset(obj):
        raise ValueError("请提供 items、wells_per_plate、defect_probability、group_sizes")
    unknown = set(obj) - required - {"overflow_limit"}
    if unknown:
        raise ValueError("未识别字段 " + ", ".join(sorted(unknown)))
    n = bounded_int(obj["items"], "items", 512)
    capacity = bounded_int(obj["wells_per_plate"], "wells_per_plate", 1_000_000)
    p = probability(obj["defect_probability"], "defect_probability")
    raw = obj["group_sizes"]
    if not isinstance(raw, list) or not raw:
        raise ValueError("group_sizes 需要非空整数列表")
    sizes = sorted({bounded_int(k, "group_sizes", n) for k in raw})
    limit = probability(obj["overflow_limit"], "overflow_limit") if "overflow_limit" in obj else None
    return Setup(n, capacity, p, tuple(sizes), limit)


def loads(n, k, p):
    """Convolve exact integer coefficients. One shared denominator for each PMF."""
    mass = {0: 1}
    denominator = 1
    for start in range(0, n, k):
        size = min(k, n - start)
        if size == 1:
            continue
        base = p.denominator**size
        good = (p.denominator - p.numerator)**size
        bad = base - good
        updated = defaultdict(int)
        for load, count in mass.items():
            if good:
                updated[load] += count * good
            if bad:
                updated[load + size] += count * bad
        mass = updated
        denominator *= base
    return mass, denominator


def plates_for(wells, capacity):
    return (wells + capacity - 1) // capacity


@dataclass
class Plan:
    k: int
    first_wells: int
    first_plates: int
    tests: Fraction
    plates: Fraction
    overflow: Fraction
    mass: dict
    total_mass: dict
    denominator: int


def evaluate(n, capacity, p, k):
    return summarize(n, capacity, k, *loads(n, k, p))


def summarize(n, capacity, k, mass, denominator):
    first_wells = plates_for(n, k)
    first_plates = plates_for(first_wells, capacity)
    total_mass = defaultdict(int)
    for load, count in mass.items():
        total_mass[first_plates + plates_for(load, capacity)] += count
    expected_tests = first_wells + Fraction(sum(i*w for i,w in mass.items()), denominator)
    expected_plates = Fraction(sum(i*w for i,w in total_mass.items()), denominator)
    overflow = Fraction(sum(w for i,w in mass.items() if i > capacity), denominator)
    return Plan(k, first_wells, first_plates, expected_tests, expected_plates, overflow,
                mass, total_mass, denominator)


def best(plans, metric):
    if not plans:
        return []
    optimum = min(getattr(plan, metric) for plan in plans)
    return sorted(plan.k for plan in plans if getattr(plan, metric) == optimum)


def compare(setup):
    plans = [evaluate(setup.n, setup.capacity, setup.p, k) for k in setup.candidates]
    return plans, choose(plans, setup.limit)


def choose(plans, limit):
    choices = {"min_tests": best(plans, "tests"), "min_plates": best(plans, "plates")}
    if limit is not None:
        feasible = [plan for plan in plans if plan.overflow <= limit]
        choices["within_limit"] = {"candidates": [x.k for x in feasible],
                                   "min_tests": best(feasible, "tests"),
                                   "min_plates": best(feasible, "plates")}
    return choices


def decimal_risk(value):
    with localcontext() as context:
        context.prec = 16
        return Decimal(value.numerator) / Decimal(value.denominator)


def percent(value):
    if value in (0, 1):
        return f"{int(value)*100}%"
    if value < Fraction(1, 10**6):
        return f"{decimal_risk(value*100):.7E}%"
    if 1-value < Fraction(1, 10**6):
        return f"100% − {percent(1-value)}"
    return f"{decimal_risk(value*100):.5f}%"


def encode(plan):
    def counts(weights):
        return [[i, str(weights[i])] for i in sorted(weights)]
    return {"k": plan.k, "round_1_wells": plan.first_wells, "round_1_plates": plan.first_plates,
            "mean_tests": float(plan.tests), "mean_plates": float(plan.plates),
            "overflow_probability": str(decimal_risk(plan.overflow)),
            "overflow_count": str(plan.overflow.numerator * (plan.denominator // plan.overflow.denominator)),
            "pmf_denominator": str(plan.denominator),
            "retest_well_counts": counts(plan.mass), "total_plate_counts": counts(plan.total_mass)}


def analyze_series(setup, masks):
    bits = [format(int(raw, 16), f"0{setup.n}b") for raw in masks]
    defect_counts = Counter(row.count("1") for row in bits)
    position_counts = [sum(bit == "1" for bit in column) for column in zip(*bits)]
    observed, shuffled = [], []
    for k in setup.candidates:
        actual, permuted = replay_distributions(setup.n, k, bits, defect_counts)
        observed.append(summarize(setup.n, setup.capacity, k, *actual))
        shuffled.append(summarize(setup.n, setup.capacity, k, *permuted))
    def describe(plans):
        return {"plans": [encode(plan) for plan in plans], "choices": choose(plans, setup.limit)}
    return {"batches": len(bits), "defects": sum(position_counts),
            "position_defect_counts": position_counts,
            "observed": describe(observed), "permuted": describe(shuffled)}


def show_series(name, data, setup, iid):
    total = data["batches"]
    marginal = Fraction(data["defects"], total * setup.n)
    print(f"\n{name} · {total} 批 · 样本总体缺陷率 {percent(marginal)} · 独立模型 p {percent(setup.p)}")
    print("组长  原序超限批数   原序超限率   保数重排超限率   独立模型超限率    平均板数(原序/重排/独立)")
    for a, b, model in zip(data["observed"]["plans"], data["permuted"]["plans"], iid):
        emp = Fraction(int(a["overflow_count"]), int(a["pmf_denominator"]))
        perm = Fraction(int(b["overflow_count"]), int(b["pmf_denominator"]))
        print(f"{a['k']:4} {a['overflow_count']:>6}/{total:<5} {percent(emp):>11}"
              f" {percent(perm):>16} {percent(model.overflow):>16}    "
              f"{a['mean_plates']:.5f} / {b['mean_plates']:.5f} / {float(model.plates):.5f}")
    if setup.limit is not None:
        for field, label in [("observed", "原序样本"), ("permuted", "保数重排")]:
            result = data[field]["choices"]["within_limit"]
            print(f"{label}超板率 ≤ {percent(setup.limit)} 的组长 {result['candidates']}")


def write_json(path, report):
    # Atomically replace a finished export, including when resuming a previous run.
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="比较合成工业元件的二阶段板位成本")
    parser.add_argument("scenario", type=Path, help="JSON 情境文件")
    parser.add_argument("--output", type=Path, help="导出各组长的精确分布及选择结果")
    parser.add_argument("--batches", type=Path, help="按生产顺序排列的二元元件记录 CSV，可按 series 分系列")
    args = parser.parse_args()
    try:
        document = json.loads(args.scenario.read_text(encoding="utf-8"), parse_float=str)
        archived = isinstance(document, dict) and "scenario" in document and "format" in document
        if archived and document["format"] not in (1, 2, 3):
            raise ValueError("暂不支持此报告格式")
        inputs = document["scenario"] if archived else document
        setup = read_setup(inputs)
        samples = {}
        if args.batches:
            samples = read_batches(args.batches, setup.n)
        elif archived and "batch_samples_hex" in document:
            samples = restore_batches(document["batch_samples_hex"], setup.n)
        plans, choices = compare(setup)
        series = {name: analyze_series(setup, rows) for name, rows in samples.items()}
        if args.output:
            if args.output.resolve() in {p.resolve() for p in (args.scenario, args.batches) if p}:
                raise ValueError("输入和输出需要不同的文件路径")
            report = {"format": 3, "scenario": inputs, "choices": choices,
                      "plans": [encode(x) for x in plans]}
            if samples:
                report.update(batch_samples_hex=samples, series=series)
            write_json(args.output, report)
    except (OSError, ValueError, csv.Error) as err:
        parser.exit(2, f"无法计算或导出：{err}\n")
    suffix = f"   合格（上限 {percent(setup.limit)}）" if setup.limit is not None else ""
    print("组长   首轮孔  首轮板    期望总测试    期望总板    复测超一板" + suffix)
    for plan in plans:
        eligible = ""
        if setup.limit is not None:
            eligible = "    是" if plan.overflow <= setup.limit else "    否"
        print(f"{plan.k:4} {plan.first_wells:7} {plan.first_plates:7}"
              f" {float(plan.tests):12.5f} {float(plan.plates):11.5f} {percent(plan.overflow):>13}{eligible}")
    print("最低测试数组长", choices["min_tests"], "；最低板数组长", choices["min_plates"])
    if setup.limit is not None:
        subset = choices["within_limit"]
        if subset["candidates"]:
            print(f"复测超一板上限 {percent(setup.limit)} 内，最低测试数组长",
                  subset["min_tests"], "；最低板数组长", subset["min_plates"])
        else:
            print("风险上限内无候选组长。可扩大候选范围或调整上限。")
    for name, result in series.items():
        show_series(name, result, setup, plans)
    if args.output:
        print("已导出精确分布", args.output)


if __name__ == "__main__":
    main()

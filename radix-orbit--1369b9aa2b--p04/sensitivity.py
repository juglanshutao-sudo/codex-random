"""逐查询重加权，计算给定查询顺序/倒序的精确平衡点。"""
import argparse
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from orbit import run


def weighted(counter, weight):
    return sum(counter.values()) + (weight - 1) * counter["trial_mod"]


def profile(queries, policy, model, weights):
    report = run(queries, policy, model)
    if report["agreements"] != len(queries):
        raise ValueError("至少一项结果不一致，无法解释成本差额")
    totals = {arm: Counter() for arm in ("order", "walk")}
    groups = {}
    states = {w: {"delta": [], "sign_reversals": []} for w in weights}
    previous = dict.fromkeys(weights, 0)
    prefixes = []
    for idx, row in enumerate(report["rows"], 1):
        if row["terminates"]:
            label = "terminating"
        elif row["cache_hits"]["order"]:
            label = "hit"
        elif policy == "none":
            label = "uncached"
        else:
            label = "miss"
        group = groups.setdefault(label, {"count": 0, "walk": Counter(), "order": Counter()})
        group["count"] += 1
        for arm in totals:
            totals[arm].update(row["cost"][arm])
            group[arm].update(row["cost"][arm])
        slope = totals["order"]["trial_mod"] - totals["walk"]["trial_mod"]
        intercept = weighted(totals["order"], 0) - weighted(totals["walk"], 0)
        equality = str(Fraction(-intercept, slope)) if slope else ("all" if not intercept else "none")
        prefixes.append({"index": idx, "input": row["query"], "cache_state": label,
                         "constant": intercept, "trial_coefficient": slope,
                         "equal_at": equality})
        for weight in weights:
            delta = intercept + weight * slope
            state = states[weight]
            state["delta"].append(delta)
            sign = (delta > 0) - (delta < 0)
            if sign:
                if previous[weight] and previous[weight] != sign:
                    state["sign_reversals"].append(idx)
                previous[weight] = sign
    return {"prefixes": prefixes, "weights": states, "group_totals": groups}


def analyze(queries, policy, model, weights):
    if not isinstance(queries, list) or not queries:
        raise ValueError("输入须为非空查询数组")
    if not weights or any(w <= 0 for w in weights):
        raise ValueError("试除事件权重须为正整数")
    return {"policy": policy, "model": model,
            "given": profile(queries, policy, model, weights),
            "reversed": profile(list(reversed(queries)), policy, model, weights)}


def main():
    cli = argparse.ArgumentParser(description="研究试除单价及查询顺序怎样改变累计成本")
    cli.add_argument("input", help="查询数组 JSON，或 - 读取标准输入")
    cli.add_argument("--weights", type=int, nargs="+", default=[1, 4, 16],
                     help="一个或多个正整数试除单价")
    cli.add_argument("--cache", choices=("shared", "none"), default="shared")
    cli.add_argument("--model", choices=("unit", "halvings"), default="unit")
    args = cli.parse_args()
    try:
        queries = json.loads(sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf8"))
        data = analyze(queries, args.cache, args.model, args.weights)
    except (OSError, ValueError) as exc:
        cli.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

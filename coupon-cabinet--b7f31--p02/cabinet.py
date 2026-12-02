"""Coupon Cabinet: exact collection probabilities over a finite draw horizon."""
import argparse
import json
import math
import sys
from fractions import Fraction
from pathlib import Path


def load_deck(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("cards"), list):
        raise ValueError("cards 必须是含卡种的数组")
    cards = data["cards"]
    if not 1 <= len(cards) <= 12:
        raise ValueError("支持 1 至 12 种卡")
    names, weights = [], []
    for card in cards:
        if not isinstance(card, dict) or not isinstance(card.get("name"), str):
            raise ValueError("每个卡种都需要名称")
        name = card["name"].strip()
        weight = card.get("weight")
        if not name or name in names:
            raise ValueError("名称必须非空且互异")
        if type(weight) is not int or not 1 <= weight <= 1_000_000:
            raise ValueError("weight 必须是 1 至 1000000 的整数")
        names.append(name)
        weights.append(weight)
    title = data.get("title", Path(path).stem)
    if not isinstance(title, str):
        raise ValueError("title 必须是文本")
    return title, names, weights


def check_work(weights, horizon):
    if not 0 <= horizon <= 500:
        raise ValueError("horizon 必须在 0 至 500 之间")
    if horizon * len(weights) * (1 << len(weights)) > 6_000_000:
        raise ValueError("子集递推超出本地工作预算，请减小 horizon 或卡种数")


def completion_curve(weights, horizon):
    """Integer counts for mask states; the denominator at time t is total**t."""
    check_work(weights, horizon)
    common = math.gcd(*weights)
    weights = [w // common for w in weights]
    size = 1 << len(weights)
    total = sum(weights)
    seen_weight = [0] * size
    gain = [[] for _ in range(size)]
    for mask in range(1, size):
        bit = mask & -mask
        seen_weight[mask] = seen_weight[mask ^ bit] + weights[bit.bit_length() - 1]
        gain[mask] = [(mask ^ (1 << i), w) for i, w in enumerate(weights) if mask & (1 << i)]
    state = [1] + [0] * (size - 1)
    curve = [Fraction(0)]
    denominator = 1
    for _ in range(horizon):
        state = [state[m] * seen_weight[m] + sum(state[s] * w for s, w in gain[m])
                 for m in range(size)]
        denominator *= total
        curve.append(Fraction(state[-1], denominator))
    return curve


def uniform_curve(types, horizon):
    """Independent count-only chain: exactly k distinct cards have appeared."""
    counts = [1] + [0] * types
    curve = [Fraction(0)]
    for draw in range(1, horizon + 1):
        counts = [0] + [k * counts[k] + (types - k + 1) * counts[k - 1]
                        for k in range(1, types + 1)]
        curve.append(Fraction(counts[-1], types ** draw))
    return curve


def quantile(curve, target):
    return next((t for t, probability in enumerate(curve) if probability >= target), None)


def exact(value):
    return {"numerator": str(value.numerator), "denominator": str(value.denominator),
            "decimal": float(value)}


def report(path, draws, target, horizon):
    title, names, weights = load_deck(path)
    if not 0 <= draws <= horizon:
        raise ValueError("draws 必须在 0 至 horizon 之间")
    if not 0 < target <= 1:
        raise ValueError("target 必须大于 0 且至多为 1")
    weighted = completion_curve(weights, horizon)
    uniform = uniform_curve(len(weights), horizon)
    budget = quantile(weighted, target)
    naive = quantile(uniform, target)
    return {
        "title": title, "cards": dict(zip(names, weights)), "horizon": horizon,
        "draws": draws, "target": str(target), "complete": exact(weighted[draws]),
        "uniform_complete": exact(uniform[draws]), "budget": budget, "uniform_budget": naive,
        "extra_draws": budget - naive if budget is not None and naive is not None else None,
        "actual_at_uniform_budget": exact(weighted[naive]) if naive is not None else None,
    }


def fraction_from_json(value):
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def percent(value, digits):
    """Round decimal percentages while preserving the distinction from 0 and 1."""
    scale = 10 ** digits
    rounded = round(value * 100 * scale)
    if value and rounded == 0:
        return f"<{1 / scale:.{digits}f}%"
    if value < 1 and rounded == 100 * scale:
        return f">{100 - 1 / scale:.{digits}f}% 且 <100%"
    return f"{rounded // scale}.{rounded % scale:0{digits}d}%"


def display(result):
    print(result["title"])
    print(f'{result["draws"]} 抽内集齐概率  {percent(fraction_from_json(result["complete"]), 4)}')
    print(f'均匀权重估算      {percent(fraction_from_json(result["uniform_complete"]), 4)}')
    target = Fraction(result["target"])
    print(f'达到 {percent(target, 2)} 的最少抽数')
    unknown = f'超过 {result["horizon"]} 抽'
    if target == 1 and len(result["cards"]) > 1:
        unknown = "有限抽数无法保证集齐"
    for label, key in (("真实权重", "budget"), ("均匀估算", "uniform_budget")):
        print(f'  {label}  {result[key] if result[key] is not None else unknown}')
    if result["extra_draws"] is not None:
        print(f'预算缺口  {result["extra_draws"]} 抽')
    if result["actual_at_uniform_budget"] is not None:
        print(f'按均匀预算实际集齐概率  {percent(fraction_from_json(result["actual_at_uniform_budget"]), 4)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", help="牌组 JSON")
    parser.add_argument("--draws", type=int, required=True, help="预算抽数")
    parser.add_argument("--target", default="0.90", help="分位目标，可用分数或小数")
    parser.add_argument("--horizon", type=int, default=200, help="搜索分位数的抽数上限")
    parser.add_argument("--json", action="store_true", help="输出可机读的精确分数")
    args = parser.parse_args()
    try:
        result = report(args.deck, args.draws, Fraction(args.target), args.horizon)
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(2, f"输入错误：{error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()

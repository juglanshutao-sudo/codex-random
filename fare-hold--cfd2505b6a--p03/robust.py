"""Exact minimax regret for a finite family of high-fare demand distributions."""
import argparse
import json
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

from fare_hold import best_holds, curve, mean_hold, pooled, read_case, tail_hold, unique_object


def read_family(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("worlds"), list):
        raise ValueError("worlds 须列出有名称和需求权重的情景")
    states = [dict(name=w["name"], mass=w.get("nominal_weight", 1),
                   forecast=w["demand"], truth=w["demand"]) for w in raw["worlds"]]
    return read_case({**raw, "states": states})


def minimax(case):
    # If q is fractional, implement it by randomising between its neighbours.
    revenues = {s.name: curve(case, s.truth) for s in case.states}
    regret = {}
    for name, values in revenues.items():
        oracle = max(values)
        regret[name] = [oracle - v for v in values]
    def profile(position):
        left = int(position)
        chance = F(position) - left
        right = min(case.capacity, left+1)
        losses = {name: v[left] + chance*(v[right]-v[left]) for name, v in regret.items()}
        worst = max(losses.values())
        return dict(lower=left, upper=right if chance else left, probability_upper=chance,
                    losses=losses, worst=worst, binding=[k for k,v in losses.items() if v == worst])
    integers = [profile(q) for q in range(case.capacity+1)]
    best_pure = min(p["worst"] for p in integers)
    # A piecewise-linear upper envelope attains its minimum at an endpoint or intersection.
    positions = {F(q) for q in range(case.capacity+1)}
    for q in range(case.capacity):
        for first, second in combinations(regret.values(), 2):
            start = first[q]-second[q]
            change = first[q+1]-second[q+1]-start
            if change and 0 < (u := -start/change) < 1:
                positions.add(q+u)
    mixed = min((profile(q) for q in sorted(positions)), key=lambda p: p["worst"])
    prob = pooled(case, "truth")
    return dict(oracle_holds={k:best_holds(v) for k,v in revenues.items()},
                pure_holds=[p["lower"] for p in integers if p["worst"]==best_pure],
                pure_worst=best_pure, mixed=mixed, nominal=profile(tail_hold(case, prob)),
                protect_mean=profile(mean_hold(case, prob)), pure_frontier=integers)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("family", type=Path, nargs="?", default=Path(__file__).parent/"cases"/"uncertain.json")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        raw = json.loads(args.family.read_text(encoding="utf-8"), object_pairs_hook=unique_object, parse_float=str)
        result = minimax(read_family(raw))
    except (OSError, KeyError, TypeError, ValueError) as error:
        ap.exit(2, f"情景读取失败：{error}\n")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        return
    m = result["mixed"]
    print("固定保护席数", result["pure_holds"], "最坏后悔", result["pure_worst"])
    print(f"相邻席位抽签 {m['lower']} / {m['upper']}，取高位的概率 {m['probability_upper']}，最坏期望后悔 {m['worst']}")
    for name, loss in m["losses"].items():
        print(f"  {name}：{loss}")


if __name__ == "__main__":
    main()

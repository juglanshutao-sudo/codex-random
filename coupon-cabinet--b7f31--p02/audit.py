"""Diagnose a collection at a fixed budget by exact missing-card counts."""
import argparse
import json
import math
from fractions import Fraction
from itertools import combinations

from cabinet import exact, fraction_from_json, load_deck, percent


def audit(deck, draws):
    title, names, weights = load_deck(deck)
    divisor = math.gcd(*weights)
    weights = [weight // divisor for weight in weights]
    total = sum(weights)
    if not 0 <= draws <= 10000 or draws * total.bit_length() > 13000:
        raise ValueError("固定预算须在 0 至 10000，且 draws × 总权重位长（约分后）≤ 13000")
    n = len(weights)
    denominator = total ** draws
    # moments[j] counts paths on which each member of a given j-subset is missing,
    # summed over j-subsets. A path with k missing kinds contributes C(k,j).
    moments = [0] * (n + 1)
    only_missing = [0] * n
    for j in range(n + 1):
        for subset in combinations(range(n), j):
            still_possible = total - sum(weights[i] for i in subset)
            paths = still_possible ** draws
            moments[j] += paths
            sign = 1 if j % 2 else -1
            for i in subset:
                only_missing[i] += sign * paths
    counts = [sum((-1) ** (j-k) * math.comb(j, k) * moments[j] for j in range(k, n+1))
              for k in range(n+1)]
    if min(*counts, *only_missing) < 0 or sum(counts) != denominator or sum(only_missing) != counts[1]:
        raise ArithmeticError("缺卡数分布质量不守恒")
    failure = denominator - counts[0]
    cards = []
    for i, name in enumerate(names):
        cards.append({"name": name,
                      "absent": exact(Fraction((total - weights[i]) ** draws, denominator)),
                      "only_absent": exact(Fraction(only_missing[i], denominator)),
                      "only_absent_given_incomplete": exact(Fraction(only_missing[i], failure))
                      if failure else None})
    return {"title": title, "draws": draws, "missing_count": [exact(Fraction(c, denominator))
                                                            for c in counts], "cards": cards}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck")
    parser.add_argument("--draws", type=int, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = audit(args.deck, args.draws)
    except (OSError, ValueError) as error:
        parser.exit(2, f"输入错误：{error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(f'{result["title"]} · 第 {args.draws} 抽后')
    for k, probability in enumerate(result["missing_count"]):
        print(f'恰缺 {k} 种  {percent(fraction_from_json(probability), 4)}')
    print("卡名  缺这张的概率  仅缺这张的概率  未集齐时仅缺这张的占比")
    for card in result["cards"]:
        rates = [percent(fraction_from_json(card[key]), 4) if card[key] is not None else "无未集齐情形"
                 for key in ("absent", "only_absent", "only_absent_given_incomplete")]
        print("  ".join([card["name"], *rates]))


if __name__ == "__main__":
    main()

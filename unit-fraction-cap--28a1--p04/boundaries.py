"""全整数上限敏感性分析。事件在同一分数的相邻上限之间配对。"""
import argparse
from pathlib import Path

from lab import scan, write_csv


def analyze(terms=4, max_b=24):
    summary, _, flips = scan(list(range(2, 41)), terms, max_b)
    transitions = []
    events = []
    for before, after in zip(summary, summary[1:]):
        groups = {"rescued": [], "new_both": [], "new_exact_only": [], "shorter": []}
        for flip in flips:
            if flip["to_D"] != after["D"]:
                continue
            if flip["before_size"] is None:
                group = "new_both" if flip["after_greedy"] else "new_exact_only"
                groups[group].append(flip["q"])
                events.append(dict(**flip, event=group))
            else:
                if flip["after_greedy"] and not flip["before_greedy"]:
                    groups["rescued"].append(flip["q"])
                    events.append(dict(**flip, event="rescued"))
                if flip["after_size"] < flip["before_size"]:
                    groups["shorter"].append(flip["q"])
                    events.append(dict(**flip, event="shorter"))
        delta = after["gap"] - before["gap"]
        if delta != len(groups["new_exact_only"]) - len(groups["rescued"]):
            raise ArithmeticError("逐题差额与截面总数不一致")
        transitions.append(dict(from_D=before["D"], to_D=after["D"],
                                gap_before=before["gap"], gap_after=after["gap"],
                                delta=delta, **{key:len(qs) for key, qs in groups.items()}))
    return summary, transitions, events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terms", type=int, default=4)
    parser.add_argument("--max-b", type=int, default=24)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        summary, transitions, events = analyze(args.terms, args.max_b)
        print(f"2 ≤ D ≤ 40，K={args.terms}，约分分母 b ≤ {args.max_b}")
        print("D   仅精确成功/所有目标    仅精确成功/精确可解")
        for row in summary:
            if row["D"] in (6,12,24,40):
                print(f"{row['D']:2}  {row['gap']}/{row['n']} = {100*row['gap']/row['n']:.2f}%"
                      f"       {row['gap']}/{row['exact']} = {100*row['gap']/row['exact']:.2f}%")
        print("差距回落区间　旧题贪心获救　两法同时新解　仅精确新解　差额变化")
        for t in transitions:
            if t["delta"] < 0:
                print(f"{t['from_D']:2} → {t['to_D']:2}       {t['rescued']:2}            {t['new_both']:2}"
                      f"           {t['new_exact_only']:2}        {t['delta']:+d}")
        for e in events:
            if e["to_D"] == 24:
                print(f"23 → 24    {e['q']:>5}    {e['event']}")
        if args.out:
            args.out.mkdir(exist_ok=True, parents=True)
            write_csv(args.out / "integer-transitions.csv", transitions, list(transitions[0]))
            write_csv(args.out / "integer-events.csv", events, [
                "q","from_D","to_D","before_size","after_size","before_greedy","after_greedy","event"])
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

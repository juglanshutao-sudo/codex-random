"""比较最低主导份额与原任务等价件数。允许指定最低份额门槛。"""
import argparse
import json
from fractions import Fraction as Q

from ledger import CASES, LABELS, POLICIES, Pool, add_pool_arguments, pool_from_args, schedule

CASES_V3 = {**CASES,
            "bend": ((24,18), (1,2), (7,5), (0,0)),
            "rect": ((6,12), (1,1), (1,3), (0,0))}


def column_tops(pool, prefix):
    """固定已承诺的最低件数，逐列取可行的 B 上端点。"""
    for a in range(prefix[0], pool.limit(pool.a) + 1):
        left = pool.remaining((a, 0))
        b = min(r // demand for r, demand in zip(left, pool.b) if demand)
        if b >= prefix[1]:
            yield (a,b)


def weight_intervals(rows):
    """精确解一维线性不等式组，包含端点、共线并列与无支持点。"""
    max_f = max(row["minimum"] for row in rows)
    max_w = max(row["work"] for row in rows)
    normalized = [(r["minimum"] / max_f if max_f else Q(0), r["work"] / max_w) for r in rows]
    for row, (fair, work) in zip(rows, normalized):
        lo, hi = Q(0), Q(1)
        for f, w in normalized:
            slope = (fair - work) - (f - w)
            if slope > 0:
                lo = max(lo, (w - work) / slope)
            elif slope < 0:
                hi = min(hi, (w - work) / slope)
            elif work < w:
                hi = -1
                break
        row["fair_weight_interval"] = [lo, hi] if lo <= hi else None


def boundary(pool, prefix=(0,0)):
    by_fairness = {}
    for counts in column_tops(pool, prefix):
        r = pool.describe(counts)
        f, w = r["sorted"][0], r["equiv"]
        row = by_fairness.get(f)
        if row is None or w > row["work"]:
            by_fairness[f] = {"minimum": f, "work": w, "allocations": [counts]}
        elif w == row["work"]:
            row["allocations"].append(counts)
    best_work = -1
    result = []
    for f in sorted(by_fairness, reverse=True):
        row = by_fairness[f]
        if row["work"] > best_work:
            result.append(row)
            best_work = row["work"]
    result.reverse()
    weight_intervals(result)
    return result


def at_floor(rows, floor):
    """前沿按最低份额递增，等价工作量严格递减。"""
    return next((r for r in rows if r["minimum"] >= floor), None)


def witness(rows, f, w):
    same = any(r["minimum"] == f and r["work"] == w for r in rows)
    if same:
        return None
    # 当最高件数并列时，前沿已保留其中最低份额最大的目标点。
    r = at_floor(rows, f)
    assert r is not None and r["work"] >= w
    return {"counts": r["allocations"][0], "minimum_gain": r["minimum"] - f,
            "work_gain": r["work"] - w}


def analyse(pool, tie="AB", admission="skip", floor=Q(0)):
    if not 0 <= floor <= 1:
        raise ValueError("最低主导份额门槛须在 0 至 1 之间")
    unrestricted = boundary(pool)
    frontiers = {(0,0): unrestricted}
    policies = {}
    for policy in POLICIES:
        counts, trace, end = schedule(pool, policy, tie, admission)
        prefix = (0,0)
        for step in trace:
            if step["tick"] >= max(pool.arrival):
                break
            prefix = tuple(step["counts"])
        if prefix not in frontiers:
            frontiers[prefix] = boundary(pool, prefix)
        actual = pool.describe(counts)
        f, w = actual["sorted"][0], actual["equiv"]
        policies[policy] = {"counts": counts, "minimum": f, "work": w,
                            "signed_share_A_minus_B": actual["shares"][0] - actual["shares"][1],
                            "prefix": prefix, "termination": end,
                            "offline_witness": witness(unrestricted, f, w),
                            "prefix_witness": witness(frontiers[prefix], f, w)}
    return {"capacity":pool.capacity, "a":pool.a, "b":pool.b, "split":pool.split,
            "arrival":pool.arrival, "tie":tie, "admission":admission, "floor":floor,
            "last_arrival_tick":max(pool.arrival), "policies":policies,
            "boundaries":[{"prefix":p, "rows":rows, "at_floor":at_floor(rows, floor)}
                          for p, rows in frontiers.items()]}


def show(report):
    print(f"最低主导份额 × 原任务等价件数   容量 {report['capacity']}   A {report['a']}   B {report['b']}")
    print(f"到达 {report['arrival']}   细分 {report['split']}   平局 {report['tie']}   准入 {report['admission']}")
    for group in report["boundaries"]:
        print("\n" + ("全局离线前沿" if group["prefix"] == (0,0) else
                      f"在双方到齐前已发 {group['prefix']} 细件 · 条件前沿"))
        print("最低份额 | 等价件数 | 可实现分配 (A,B) | 公平权重区间")
        for row in group["rows"]:
            interval = row["fair_weight_interval"]
            label = "任一加权和均选不到" if interval is None else " 至 ".join(map(str, interval))
            print(f"{row['minimum']} | {row['work']} | {row['allocations']} | {label}")
        chosen = group["at_floor"]
        print(f"最低份额门槛 {report['floor']} → " + (f"最多 {chosen['work']} 个等价任务" if chosen else "不可达"))
    for name, p in report["policies"].items():
        print(f"\n{LABELS[name]}  {p['counts']}  最低份额 {p['minimum']}  等价件数 {p['work']}  "
              f"A 减 B 份额 {p['signed_share_A_minus_B']}")
        for key, title in (("offline_witness","全局"), ("prefix_witness","保留承诺")):
            point = p[key]
            print("  " + title + (" · 已在前沿" if point is None else
                  f" · 支配见证 {point['counts']}，份额增 {point['minimum_gain']}，件数增 {point['work_gain']}"))


def floor_argument(value):
    try:
        return Q(value)
    except (ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("请使用整数、小数或分母非零的分数") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_pool_arguments(parser, CASES_V3, "bend")
    parser.add_argument("--floor", type=floor_argument, default=Q(0), help="最低份额，如 7/24")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = analyse(pool_from_args(args, CASES_V3),args.tie,args.admission,args.floor)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report,ensure_ascii=False,default=str,indent=2))
    else:
        show(report)


if __name__ == "__main__":
    main()

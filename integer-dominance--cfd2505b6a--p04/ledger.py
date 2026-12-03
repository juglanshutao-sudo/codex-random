"""两租户单池整任务准入实验。所有比较都使用整数或 Fraction。"""
from argparse import ArgumentParser
from dataclasses import dataclass
from fractions import Fraction as Q
from json import dumps


CASES = {
    "tradeoff": ((12, 12), (6, 1), (1, 1), (0, 0)),
    "coarse": ((13, 11), (5, 2), (1, 4), (0, 0)),
    "complements": ((12, 12), (5, 1), (1, 5), (0, 0)),
    "symmetric": ((10, 10), (3, 1), (1, 3), (0, 0)),
    "tiebreak": ((8, 8), (1, 3), (1, 7), (0, 0)),
    "single": ((12, 12), (2, 0), (2, 0), (0, 0)),
    "late": ((12, 12), (6, 1), (1, 1), (0, 2)),
    "disjoint": ((6, 10), (3, 0), (0, 2), (0, 0)),
}
POLICIES = ("dominant", "count", "cpu")
LABELS = {"dominant": "主导份额", "count": "任务数", "cpu": "CPU 份额", "fair": "整数公平",
          "volume": "最多件数", "fluid": "连续 DRF"}


@dataclass(frozen=True)
class Pool:
    capacity: tuple
    a: tuple
    b: tuple
    arrival: tuple = (0, 0)
    split: int = 1

    def __post_init__(self):
        vectors = (self.capacity, self.a, self.b, self.arrival)
        if any(len(v) != 2 or any(type(x) is not int or x < 0 for x in v) for v in vectors):
            raise ValueError("容量、作业和到达均需要两个非负整数")
        if min(self.capacity) == 0 or type(self.split) is not int or self.split < 1:
            raise ValueError("两项容量与细分数均须为正")
        for v in (self.a, self.b):
            if not any(v) or any(x > c for x, c in zip(v, self.units)):
                raise ValueError("每个租户的一件细分任务须有需求且单独放得下")
        if (1 + self.limit(self.a)) * (1 + self.limit(self.b)) > 200_000:
            raise ValueError("枚举外接矩形超过 200000 点，请降低容量或细分数")

    @property
    def units(self):
        return tuple(c * self.split for c in self.capacity)

    def limit(self, unit):
        return min(c // x for c, x in zip(self.units, unit) if x)

    def remaining(self, counts):
        i, j = counts
        return tuple(c - i * x - j * y for c, x, y in zip(self.units, self.a, self.b))

    @property
    def weights(self):
        # 双方的主导份额可用同一分母表示，避免浮点平局。
        h, k = self.units
        return tuple(max(x * k, y * h) for x, y in (self.a, self.b))

    def describe(self, counts):
        denominator = self.units[0] * self.units[1]
        shares = [Q(n * w, denominator) for n, w in zip(counts, self.weights)]
        remaining = self.remaining(counts)
        return {
            "utilization": [1 - Q(r, c) for r, c in zip(remaining, self.units)],
            "counts": list(counts), "shares": shares, "sorted": sorted(shares),
            "equiv": Q(sum(counts), self.split),
            "remaining": [Q(x, self.split) for x in remaining]
        }


def schedule(pool, policy="dominant", tie="AB", admission="skip"):
    """发一件后重新选人；stop 按已到达者先选，skip 先剔除放不下者。"""
    if admission not in ("skip", "stop"):
        raise ValueError("准入模式应为 skip 或 stop")
    counts = [0, 0]
    arrival_order = [ord(ch) - ord("A") for ch in tie]
    weights = {"dominant": pool.weights, "count": (1, 1),
               "cpu": (pool.a[0], pool.b[0])}[policy]
    specs = (pool.a, pool.b)
    t = 0
    trace = []
    while True:
        remaining = pool.remaining(counts)
        fits = [i for i in arrival_order if all(x <= r for x, r in zip(specs[i], remaining))]
        ready = [i for i in arrival_order if pool.arrival[i] <= t]
        if admission == "stop":
            candidates = ready
        else:
            if not fits:
                reason, blocked = "no_fit", None
                break
            candidates = [i for i in fits if i in ready]
        if not candidates:
            pending = arrival_order if admission == "stop" else fits
            t = min(pool.arrival[i] for i in pending)
            continue
        scores = [weights[i] * counts[i] for i in range(2)]
        chosen = min(candidates, key=scores.__getitem__)
        if chosen not in fits:
            reason, blocked = "selected_blocked", "AB"[chosen]
            break
        counts[chosen] += 1
        trace.append({"tick": t, "eligible": "".join("AB"[i] for i in candidates),
                      "equal_priority": len(candidates) == 2 and scores[0] == scores[1],
                      "award": "AB"[chosen], "counts": counts.copy(),
                      "remaining": [Q(x, pool.split) for x in pool.remaining(counts)]})
        t += 1
    terminal = {"tick": t, "reason": reason, "blocked_tenant": blocked,
                "ready": "".join("AB"[i] for i in ready),
                "ready_and_fit": "".join("AB"[i] for i in ready if i in fits),
                "remaining": [Q(x, pool.split) for x in remaining]}
    return tuple(counts), trace, terminal


def dispatch(pool, policy="dominant", tie="AB"):
    counts, steps, _ = schedule(pool, policy, tie)
    return counts, steps


def fluid(pool):
    """连续等速增加主导份额，达到某维上限后冻结使用该维的租户。"""
    specs = (pool.a, pool.b)
    den = pool.units[0] * pool.units[1]
    rates = [Q(den, w) for w in pool.weights]
    n = [Q(0), Q(0)]
    active = {0, 1}
    while active:
        remaining = pool.remaining(n)
        slopes = [sum(rates[i] * specs[i][r] for i in active) for r in range(2)]
        time_to_full = [(remaining[r] / s, r) for r, s in enumerate(slopes) if s]
        step = min(t for t, r in time_to_full)
        for i in active:
            n[i] += rates[i] * step
        full = [r for t, r in time_to_full if t == step]
        active = {i for i in active if not any(specs[i][r] for r in full)}
    return tuple(n)


def lattice(pool):
    """按 A 的件数逐列计算可行区间。边界目标为词典序公平与总件数。"""
    ca, cb = pool.units
    ax, ay = pool.a
    bx, by = pool.b
    wa, wb = pool.weights
    best_score = (-1, -1)
    maximum = -1
    fair, volume, boundary = [], [], []
    total = 0
    for a in range(pool.limit(pool.a) + 1):
        limits = [(c - a * x) // y for c, x, y in ((ca, ax, bx), (cb, ay, by)) if y]
        last = min(limits)
        total += last + 1
        # 本列中 B 越多，两项目标均严格提高，内点不会是最优。
        b = last
        point = (a, b)
        score = tuple(sorted((a * wa, b * wb)))
        jobs = a + b
        if score > best_score:
            best_score, fair = score, []
        if score == best_score:
            fair.append(point)
        if jobs > maximum:
            maximum, volume = jobs, []
        if jobs == maximum:
            volume.append(point)
        boundary.append((score, jobs, point))

    frontier = []
    max_jobs = -1
    previous = None
    for score, jobs, point in sorted(boundary, reverse=True):
        if jobs > max_jobs or (score, jobs) == previous:
            frontier.append(point)
            max_jobs = jobs
            previous = (score, jobs)
    return {"feasible": total, "fair": fair, "volume": volume, "frontier": sorted(frontier)}


def run(pool, tie="AB", trace=False, admission="skip", explain_stop=False):
    reference = lattice(pool)
    report = {"capacity": pool.capacity, "a": pool.a, "b": pool.b,
              "arrival": pool.arrival, "split": pool.split, "tie": tie,
              "feasible": reference["feasible"], "policies": {}}
    for name in POLICIES:
        counts, steps, stop = schedule(pool, name, tie, admission)
        row = pool.describe(counts)
        remaining = pool.remaining(counts)
        row["blocked_by"] = {
            tenant: [dim for dim, x, r in zip(("CPU", "memory"), spec, remaining) if x > r]
            for tenant, spec in zip("AB", (pool.a, pool.b))}
        if explain_stop or admission == "stop":
            row["termination"] = stop
            report["admission"] = admission
        if trace:
            row["trace"] = steps
        report["policies"][name] = row
    for name in ("fair", "volume"):
        opts = reference[name]
        row = pool.describe(opts[0])
        row["optima"] = opts
        report["policies"][name] = row
    report["policies"]["fluid"] = pool.describe(fluid(pool))
    report["frontier"] = reference["frontier"]
    return report


def pair(s):
    try:
        a, b = s.split(",")
        return int(a), int(b)
    except ValueError:
        raise ValueError("输入须为两个以逗号分隔的整数") from None


def add_pool_arguments(parser, cases=CASES, default="tradeoff"):
    parser.add_argument("--case", choices=cases, default=default, help="内置案例")
    for key, title in (("capacity", "CPU,内存"), ("a", "A 每原任务需求"), ("b", "B 每原任务需求"),
                       ("arrival", "A,B 到达的派发时点")):
        parser.add_argument("--" + key, type=pair, help=title)
    parser.add_argument("--split", type=int, default=1, help="每个原任务细分为 K 件")
    parser.add_argument("--tie", choices=["AB", "BA"], default="AB", help="同优先级的决胜顺序")
    parser.add_argument("--admission", choices=["skip", "stop"], default="skip",
                        help="skip 跳过装不下者，stop 遇首个被选中且装不下者即停")


def pool_from_args(args, cases=CASES):
    values = [getattr(args, key) or default for key, default in
              zip(("capacity", "a", "b", "arrival"), cases[args.case])]
    return Pool(*values, args.split)


def main():
    parser = ArgumentParser(description="两种资源的一席 · 整任务准入实验")
    add_pool_arguments(parser)
    parser.add_argument("--trace", action="store_true", help="逐步显示策略决策")
    parser.add_argument("--json", action="store_true", help="输出完整的机器可读记录")
    args = parser.parse_args()
    try:
        pool = pool_from_args(args)
        report = run(pool, args.tie, args.trace, args.admission, explain_stop=True)
    except ValueError as e:
        parser.error(str(e))
    if args.json:
        print(dumps(report, default=str, ensure_ascii=False, indent=2))
        return
    print(f"两种资源的一席  /  总容量 {pool.capacity}   A {pool.a}   B {pool.b}")
    print(f"到达 {pool.arrival}   平局 {args.tie}   细分 {args.split}   可行整数点 {report['feasible']}")
    print("准入规则", {"skip": "跳过受阻者", "stop": "首选受阻即停"}[args.admission])
    print("策略      | A,B 细件数 | A,B 主导份额 | 原任务等价数 | CPU,内存余量")
    for name, row in report["policies"].items():
        cells = [", ".join(map(str, row[k])) for k in ("counts", "shares", "remaining")]
        print(f"{LABELS[name]} | {cells[0]} | {cells[1]} | {row['equiv']} | {cells[2]}")
        if "optima" in row and len(row["optima"]) > 1:
            print(f"  并列解 {len(row['optima'])} 组；完整列表见 --json")
        if args.trace and "trace" in row:
            for s in row["trace"]:
                flag = "（平局）" if s["equal_priority"] else ""
                print(f"  t={s['tick']} 可选 {s['eligible']} → {s['award']}{flag}  "
                      f"累计 {s['counts']}  余量 {', '.join(map(str, s['remaining']))}")
        if "termination" in row and (args.trace or args.admission == "stop"):
            e = row["termination"]
            cause = "无作业可放" if e["reason"] == "no_fit" else f"选中 {e['blocked_tenant']}，需求超出余量"
            print(f"  t={e['tick']} 停止 · {cause} · 此刻仍可放 {e['ready_and_fit'] or '无'}")
    online = report["policies"]["dominant"]
    print("主导策略终局利用率（CPU,内存）", ", ".join(map(str, online["utilization"])))
    print("下一件被哪些资源挡住", "  ".join(f"{i} → {','.join(dims) or '可放'}" for i, dims in online["blocked_by"].items()))
    print("公平与件数的非支配点（A,B 细件数）", report["frontier"])


if __name__ == "__main__":
    main()

"""独立的全参照检查；只调用产品的 solve 接口，不复用其选择和剪枝代码。"""
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm

from lab import solve


def check_grid():
    qs = [Fraction(a, b) for b in range(2, 25) for a in range(1, b) if gcd(a, b) == 1]
    scale = lcm(*range(2, 41))
    targets = {int(q * scale): q for q in qs}
    best = {}
    cases = 0
    subsets = 0
    for cap in range(2, 41):
        for length in range(1, min(cap - 1, 4) + 1):
            for prefix in combinations(range(2, cap), length - 1):
                ds = prefix + (cap,)
                subsets += 1
                q = targets.get(sum(scale // d for d in ds))
                if q is not None:
                    key = length, ds
                    if q not in best or key < best[q]:
                        best[q] = key
        for q in qs:
            # Ascending linear scan is independent of reciprocal ceiling.
            greedy = []
            rem = q
            for d in range(2, cap + 1):
                if Fraction(1, d) <= rem:
                    greedy.append(d)
                    rem -= Fraction(1, d)
            for terms in range(1, 5):
                result = solve(q, cap, terms)
                size, witness = best.get(q, (0, ()))
                want = witness if size <= terms else ()
                assert tuple(result["exact"]["ds"]) == want, (q, cap, terms)
                assert result["greedy"]["ds"] == greedy[:terms], (q, cap, terms)
                success = rem == 0 and len(greedy) <= terms
                assert (result["greedy"]["status"] == "found") == success
                cases += 1
    print(f"全域检查：{len(qs)} 个目标、39 个 D、4 个 K，共 {cases} 对。")
    print(f"独立枚举 {subsets} 个短式；最短见证、贪心轨迹和贪心可行性全部吻合。")


def check_references():
    q = Fraction(18, 23)
    eppstein = solve(q, 40, 4)
    g = eppstein["greedy"]
    assert g["ds"] == [2, 4, 31] and g["next_d"] == 2852
    print(f"Eppstein 18/23：已取 {g['ds']}，剩 {g['remaining']}，下一分母 {g['next_d']}。")
    # Only 23 is divisible by 23 among 2,...,40. Clearing all
    # denominators gives a necessary condition modulo 23 at any length.
    scale = lcm(*range(2, 41))
    reachable = {0}
    for d in range(2, 41):
        reachable |= {(v + scale // d) % 23 for v in reachable}
    target = int(q * scale) % 23
    assert target not in reachable
    print(f"整数刻度 L={scale}；模 23 所有子集可达 {sorted(reachable)}，目标余数 {target}。")
    print("18/23 在分母 2…40 中任意项数均无解；此结论来自独立同余证书。")
    all_reps = []
    domain = range(2, 13)
    for size in range(1, len(domain) + 1):
        for ds in combinations(domain, size):
            if sum(Fraction(1, d) for d in ds) == Fraction(5, 12):
                all_reps.append(ds)
    assert all_reps == [(3, 12), (4, 6)]
    print(f"5/12 在 2…12 的所有 2047 个非空子集中的全部表示：{all_reps}。")
    for cap in (9, 10, 19, 20):
        run = solve(Fraction(11, 20), cap, 4)
        print(f"11/20，D={cap}，最短见证 {run['exact']['ds']}，贪心 {run['greedy']['status']}。")


if __name__ == "__main__":
    check_grid()
    check_references()

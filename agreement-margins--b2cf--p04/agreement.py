"""Exact agreement bounds for two binary raters. Python 3.10+, standard library."""
import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import groupby


@dataclass(frozen=True)
class Table:
    cells: tuple[int, int, int, int]
    kappa: F | None
    ac1: F

    def record(self):
        a, b, c, d = self.cells
        n = a + b + c + d
        p, q = F(a + b, n), F(a + c, n)
        pooled = (p + q) / 2
        return dict(cells=self.cells, positive_counts=[a + b, a + c],
                    observed=F(a + d, n), kappa=self.kappa, ac1=self.ac1,
                    chance_kappa=p*q + (1-p)*(1-q),
                    chance_ac1=2*pooled*(1-pooled),
                    positive_agreement=ratio(2*a, 2*a+b+c),
                    negative_agreement=ratio(2*d, 2*d+b+c))


def ratio(num, den):
    return F(num, den) if den else None


def measure(cells):
    a, b, c, d = cells
    n = sum(cells)
    if any(x < 0 for x in cells) or not n:
        raise ValueError("cells must be nonnegative with a positive total")
    r, s = a+b, a+c
    observed = F(a+d, n)
    e_k = F(r*s + (n-r)*(n-s), n*n)
    e_a = F((r+s)*(2*n-r-s), 2*n*n)
    return Table(tuple(cells), ratio(observed-e_k, 1-e_k), (observed-e_a)/(1-e_a))


def tables(n, agree, r1=None, r2=None, gap=None):
    if n < 1 or not 0 <= agree <= n:
        raise ValueError("need n >= 1 and 0 <= agree <= n")
    r1 = (0, n) if r1 is None else r1
    r2 = (0, n) if r2 is None else r2
    if any(not 0 <= lo <= hi <= n for lo, hi in (r1, r2)):
        raise ValueError("positive-count intervals must satisfy 0 <= LO <= HI <= n")
    if gap is not None and not 0 <= gap <= n:
        raise ValueError("gap must satisfy 0 <= gap <= n")
    disagreements = n-agree
    # r1+r2 = 2a + disagreements. Bounds on each rater cut the range of a.
    a_low = max(0, (r1[0] + r2[0] - disagreements + 1)//2)
    a_high = min(agree, (r1[1] + r2[1] - disagreements)//2)
    for a in range(a_low, a_high+1):
        b_low = max(0, r1[0]-a, a+disagreements-r2[1])
        b_high = min(disagreements, r1[1]-a, a+disagreements-r2[0])
        if gap is not None:
            b_low = max(b_low, (disagreements-gap+1)//2)
            b_high = min(b_high, (disagreements+gap)//2)
        for b in range(b_low,b_high+1):
            yield measure((a,b,disagreements-b,agree-a))


def unrestricted_certificate(n, agree):
    """Construct a reversal witness without scanning the unconstrained tables."""
    if n < 1 or not 0 <= agree <= n:
        raise ValueError("need n >= 1 and 0 <= agree <= n")
    witness = None
    if 2 <= agree < n:
        half = agree//2
        rows = [measure((agree,0,n-agree,0)), measure((half,0,n-agree,agree-half))]
        assert rows[0].kappa < rows[1].kappa and rows[0].ac1 > rows[1].ac1
        witness = [r.record() for r in rows]
    return dict(n=n, agree=agree, scope="no marginal restrictions", reversal=witness)


def orbit_key(cells):
    a, b, c, d = cells
    return min(cells, (a,c,b,d), (d,c,b,a), (d,b,c,a))


def representatives(rows):
    reps = {}
    for row in rows:
        reps.setdefault(orbit_key(row.cells), row)
    return list(reps.values())


def reversal(reps):
    # After each equal-kappa group, keep the highest AC1 among smaller kappas.
    ordered = sorted((row for row in reps if row.kappa is not None),
                     key=lambda row: row.kappa)
    prior = None
    for _, group in groupby(ordered, key=lambda row: row.kappa):
        group_best = None
        for row in group:
            if prior is not None and prior.ac1 > row.ac1:
                return prior, row
            if group_best is None or group_best.ac1 < row.ac1:
                group_best = row
        if prior is None or prior.ac1 < group_best.ac1:
            prior = group_best
    return None


def pair_count(counts):
    return sum(v*(v-1)//2 for v in counts.values())


def analyse(n, agree, r1=None, r2=None, gap=None):
    rows = list(tables(n, agree, r1, r2, gap))
    bounds = {}
    for field in ("kappa", "ac1"):
        by_value = {}
        for row in rows:
            value = getattr(row, field)
            if value is not None:
                by_value.setdefault(value, []).append(row.cells)
        lo, hi = min(by_value, default=None), max(by_value, default=None)
        bounds[field] = dict(min=lo, max=hi, distinct=len(by_value),
                             undefined=sum(getattr(row, field) is None for row in rows),
                             at_min=by_value.get(lo, []), at_max=by_value.get(hi, []))
    reps = representatives(rows)
    valid = [r for r in reps if r.kappa is not None]
    witness = reversal(valid)
    return dict(n=n, agree=agree, raw_agreement=F(agree, n),
                filters=dict(r1=r1, r2=r2, max_gap=gap),
                feasible=len(rows), symmetry_classes=len(reps), bounds=bounds,
                comparable_classes=len(valid),
                ties_on_classes=dict(kappa=pair_count(Counter(r.kappa for r in valid)),
                                     ac1=pair_count(Counter(r.ac1 for r in valid)),
                                     both=pair_count(Counter((r.kappa,r.ac1) for r in valid))),
                reversal=[r.record() for r in witness] if witness else None)


def dump(data):
    print(json.dumps(data, default=str, ensure_ascii=False, indent=2))


def display(result):
    print(f"N={result['n']}  A={result['agree']}  原始同意率 {result['raw_agreement']}")
    print(f"可行表 {result['feasible']} 张，评分者换位/标签翻转后 {result['symmetry_classes']} 类")
    if not result["feasible"]:
        print("这些边际条件下没有可行表。")
        return
    for name, bounds in result["bounds"].items():
        print(f"{name}: {bounds['distinct']} 种数值，未定义 {bounds['undefined']} 张")
        for label, key in (("下界","min"), ("上界","max")):
            cells = bounds["at_"+key]
            if cells:
                print(f"  {label} {bounds[key]}，{len(cells)} 张达到，例如 {cells[0]}")
    print("有数值的对称类之间的无序平局对", result["ties_on_classes"])
    if result["reversal"]:
        print("同意率平局。κ 更偏好第二张，AC1 更偏好第一张。")
        for row in result["reversal"]:
            print(f"  {row['cells']}  κ={row['kappa']}  AC1={row['ac1']}"
                  f"  阳/阴专项同意率 {row['positive_agreement']} / {row['negative_agreement']}")
    else:
        print("这些条件下没有严格反序的表对。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(required=True, dest="command")
    for name in ("bounds", "rows"):
        sub = subs.add_parser(name, help="边界与反序证据" if name == "bounds" else "导出所有可行表为 CSV")
        sub.add_argument("n", type=int)
        sub.add_argument("agree", type=int)
        sub.add_argument("--r1", nargs=2, type=int, metavar=("LO","HI"))
        sub.add_argument("--r2", nargs=2, type=int, metavar=("LO","HI"))
        sub.add_argument("--gap", type=int, help="两位评分者阳性数差的绝对值上限")
        if name == "bounds":
            sub.add_argument("--json", action="store_true", help="含全部达到上下界的表")
    first = subs.add_parser("first", help="搜索最小严格反序，输出已检查的条件")
    first.add_argument("limit", type=int, nargs="?", default=12)
    proof = subs.add_parser("certificate", help="无额外边际限制时的严格反序存在判定和见证")
    proof.add_argument("n", type=int)
    proof.add_argument("agree", type=int)
    score = subs.add_parser("score", help="检查具体一张表")
    score.add_argument("cells", nargs=4, type=int, metavar="CELL")
    args = parser.parse_args()
    try:
        if args.command == "certificate":
            dump(unrestricted_certificate(args.n,args.agree))
        elif args.command == "score":
            dump(measure(args.cells).record())
        elif args.command == "first":
            if args.limit < 1:
                raise ValueError("limit must be positive")
            checked = []
            for n in range(1, args.limit+1):
                for a in range(n+1):
                    result = analyse(n, a)
                    checked.append([n, a, result["feasible"]])
                    if result["reversal"]:
                        dump(dict(checked=checked, first=result))
                        return
            dump(dict(checked=checked, first=None))
        elif args.command == "bounds":
            result = analyse(args.n, args.agree, args.r1, args.r2, args.gap)
            (dump if args.json else display)(result)
        else:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            iterator = tables(args.n, args.agree, args.r1, args.r2, args.gap)
            head = next(iterator, None)  # Validate even if the domain is empty.
            writer.writerow(["++","+-","-+","--","kappa","ac1"])
            if head is not None:
                writer.writerow([*head.cells, head.kappa, head.ac1])
                for row in iterator:
                    writer.writerow([*row.cells, row.kappa, row.ac1])
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

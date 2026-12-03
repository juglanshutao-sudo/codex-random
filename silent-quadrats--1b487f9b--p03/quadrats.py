"""单季、常数探测率占域模型。仅需 Python 标准库。"""
import argparse
import csv
import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Survey:
    n: int
    k: int
    seen: int
    hits: int


def summarize(histories):
    if not histories:
        raise ValueError("没有含有效访问的站点")
    effort = {len(h.replace(".", "")) for h in histories}
    if len(effort) != 1 or 0 in effort:
        raise ValueError("每站有效访问数须相同且至少一次；请核查失访（.）和调查设计")
    return Survey(sum(histories.values()), effort.pop(),
                  sum(n for h,n in histories.items() if "1" in h),
                  sum(n*h.count("1") for h,n in histories.items()))


def read_histories(path, first=None):
    histories = Counter()
    calendar = None
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["history","count"]:
            raise ValueError("首行应为 history,count")
        for row in reader:
            h = row["history"] or ""
            if not h or set(h)-set("01.") or None in row:
                raise ValueError(f"第 {reader.line_num} 行历史无效，仅接受 0、1、.")
            try:
                count = int(row["count"])
                if count < 1:
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError(f"第 {reader.line_num} 行站点数应为正整数") from None
            if calendar is None:
                calendar = len(h)
            if len(h) != calendar:
                raise ValueError(f"第 {reader.line_num} 行访问列数不符；失访请填 .")
            if first is not None and not 1 <= first <= len(h):
                raise ValueError("--first 超出调查访问列数")
            histories[h[:first]] += count
    no_visit = sum(n for h,n in histories.items() if not h.strip("."))
    if no_visit:
        scope = f"前 {first} 个计划访问位置" if first is not None else "整个调查期"
        raise ValueError(f"{scope}内 {no_visit} 个站点全缺访；不能作为零检出，请核查设计")
    summarize(histories)
    return histories


def ever(p, k):
    return 1.0 if p == 1 else -math.expm1(k * math.log1p(-p))


def clog(count, probability):
    if count == 0:
        return 0.0
    return count * math.log(probability) if probability > 0 else -math.inf


def null_log(psi, p, k):
    # log(sum) computed with the two components intact near psi=1 and p=1.
    if psi == 1:
        return clog(k, 1-p)
    if psi == 0 or p == 0:
        return 0.0
    if psi*ever(p,k) <= .5:
        return math.log1p(-psi*ever(p,k))
    return math.log((1-psi) + psi*(1-p)**k)


def loglik(s, psi, p):
    result = clog(s.seen, psi) + clog(s.hits, p) + clog(s.seen*s.k-s.hits, 1-p)
    if s.n > s.seen:
        result += (s.n-s.seen)*null_log(psi,p,s.k)
    return result


def conditional_psi(s, p):
    q = ever(p,s.k)
    return min(1.0, s.seen/(s.n*q)) if q else 0.0


def fit(s):
    d = s.seen/s.n
    if not s.seen:
        return dict(status="all_zero_axes", psi=None, p=None, ll=0., ridge="ψ=0 或 p=0")
    if s.k == 1 and s.seen < s.n:
        return dict(status="one_visit_ridge", psi=None, p=None, ll=loglik(s,1,d), ridge=f"ψp={d:.12g}")
    # At psi=1 the best p is T/(NK). The occupancy constraint is active
    # iff D/N >= 1 - (1-p)^K there. Integer powers keep an exact equality
    # distinct from an arbitrarily close interior solution.
    attempts = s.n*s.k
    common = math.gcd(attempts, s.hits)
    denom = attempts // common
    missed = (attempts - s.hits) // common
    if s.hits == s.k*s.seen:
        psi, p, status = d, 1.0, "boundary"
    elif (s.n - s.seen) * denom**s.k <= s.n * missed**s.k:
        psi, p, status = 1.0, s.hits/attempts, "boundary"
    else:
        # Conditional on being detected at least once: E[Y|Y>0] = Kp / q.
        target = s.hits/s.seen
        low, high = 0., 1.
        for _ in range(60):
            p = (low+high)/2
            if s.k*p/ever(p,s.k) < target:
                low = p
            else:
                high = p
        p = (low+high)/2
        psi, status = conditional_psi(s,p), "interior"
    return dict(status=status, psi=psi, p=p, ll=loglik(s,psi,p), ridge=None)


def fixed_p(s, p):
    psi = conditional_psi(s,p)
    return psi, loglik(s,psi,p)


def profile_support(s, ans, drop=1.0):
    """Continuous p values within drop log units of the maximum."""
    if not math.isfinite(drop) or drop <= 0:
        raise ValueError("--drop 须为正的有限对数单位")
    cutoff = ans["ll"] - drop
    peak = ans["p"] if ans["p"] is not None else s.seen/s.n

    def edge(end):
        if fixed_p(s,end)[1] >= cutoff:
            return end
        outside, inside = end, peak
        for _ in range(60):
            point = (outside+inside)/2
            if fixed_p(s,point)[1] >= cutoff:
                inside = point
            else:
                outside = point
        return inside

    return {"drop":drop, "lower":edge(0.0), "upper":edge(1.0)}


def contributions(histories, psi, p):
    for h,n in sorted(histories.items()):
        k = len(h.replace(".",""))
        hits = h.count("1")
        ll = loglik(Survey(1,k,int(hits>0),hits),psi,p)
        yield [h,n,k,hits,math.exp(ll),n*ll]


def csv_file(path, head, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(head)
        writer.writerows(rows)


def run(path, first, out, resolution, drop=1.0):
    histories = read_histories(path, first)
    s = summarize(histories)
    ans = fit(s)
    support = profile_support(s,ans,drop)
    if not 10 <= resolution <= 400:
        raise ValueError("--grid 须在 10 到 400 之间")
    print(f"站点 {s.n}，每站有效访问 {s.k}，曾检出站点 {s.seen}，累计检出 {s.hits}")
    print(f"朴素占域率 {s.seen/s.n:.6f}；诊断 {ans['status']}")
    if ans["ridge"]:
        print(f"最大似然集合 {ans['ridge']}")
    else:
        print(f"占域率 ψ={ans['psi']:.8f}，单次探测率 p={ans['p']:.8f}")
    print(f"探测率 p 的剖面支持范围 [{support['lower']:.6f}, {support['upper']:.6f}]（距峰值至多 {drop:g} 对数单位）")
    if out:
        out.mkdir(parents=True,exist_ok=True)
        # A named representative makes the per-history accounting explicit on a ridge.
        psi,p = ((ans["psi"],ans["p"]) if ans["p"] is not None else
                 (1.0,s.seen/s.n) if s.seen else (0.0,1.0))
        summary = dict(**vars(s), naive=s.seen/s.n, **ans, profile_p=support, contribution_at={"psi":psi,"p":p})
        (out/"estimate.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        csv_file(out/"histories.csv",["history","count","effective_visits","detections","probability","loglik_sum"],
                 contributions(histories,psi,p))
        grid = [i/resolution for i in range(resolution+1)]
        csv_file(out/"surface.csv",["psi","p","delta_loglik"],
                 ([x,y,loglik(s,x,y)-ans["ll"]] for y in grid for x in grid))
        csv_file(out/"profile.csv",["p","best_psi","delta_loglik"],
                 ([y,x,ll-ans["ll"]] for y in grid for x,ll in [fixed_p(s,y)]))
        print(f"表格与估计已写至 {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="CSV: history,count（0 未检出，1 检出，. 缺访）")
    parser.add_argument("--first",type=int,help="仅取前几次计划访问")
    parser.add_argument("--out",type=Path,help="输出估计、逐历史、似然面与剖面 CSV")
    parser.add_argument("--grid",type=int,default=100,help="每轴等分数，默认 100")
    parser.add_argument("--drop",type=float,default=1.0,help="探测率剖面允许下降的对数单位，默认 1")
    args = parser.parse_args()
    try:
        run(args.input,args.first,args.out,args.grid,args.drop)
    except (ValueError,OSError,csv.Error) as exc:
        parser.exit(2,f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    main()

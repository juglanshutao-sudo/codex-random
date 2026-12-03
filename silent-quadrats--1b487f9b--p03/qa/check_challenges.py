"""V3 acceptance: independent moments, probability, support, output checks."""
import argparse
import csv
import math
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from quadrats import fit, profile_support, read_histories, summarize


def records(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def independent_profile(rows,p):
    """Maximize the direct raw-history expression over psi by ternary search."""
    def direct(psi):
        ans = 0.
        for h,n in rows.items():
            raw = psi*math.prod(p if v=="1" else 1-p for v in h if v!=".")
            if "1" not in h:
                raw += 1-psi
            if raw == 0: return -math.inf
            ans += n*math.log(raw)
        return ans
    a,b=0.,1.
    for _ in range(65):
        left,right=(2*a+b)/3,(a+2*b)/3
        if direct(left) < direct(right): a=left
        else: b=right
    return max(direct(0.),direct(1.),direct((a+b)/2))


def verify(out):
    # Marginalize the two latent states independently using only counts of hits;
    # compare conditionally exchangeable histories and both model projections.
    hist=records(out/"heterogeneity"/"predictions.csv")
    for row in hist:
        h=row["history"]
        k,r=len(h),h.count("1")
        mixed=(F(1,2) if not r else F(0)) + F(1,4)*(F(9**r+9**(k-r),10**k))
        equiv=(1-F(25,82) if not r else F(0))+F(25,82)*F(41,50)**r*F(9,50)**(k-r)
        assert F(row["mixture_probability_exact"])==mixed
        assert F(row["two_visit_model_prediction_exact"])==equiv
        if k==2: assert mixed==equiv
        if k==3 and r==3: assert mixed-equiv==F(9,625)
    summaries=records(out/"heterogeneity"/"summary.csv")
    assert float(summaries[0]["max_abs_refit_difference"])<1e-14
    assert float(summaries[1]["max_abs_refit_difference"])>.03
    print("双访全部概率完全相等；三访 111 相差 9/625，三访重拟合最大残差逾 .03。")

    for file,direction in [("budget.csv",1),("budget_high.csv",-1)]:
        rows={int(r["k"]):r for r in records(out/file) if r["method"]=="joint"}
        assert int(rows[1]["n_estimates"]) == 0
        assert all(int(r["sites"])*k ==480 for k,r in rows.items())
        diff=float(rows[2]["rmse_psi"])-float(rows[8]["rmse_psi"])
        se=math.hypot(float(rows[2]["mcse_rmse"]),float(rows[8]["mcse_rmse"]))
        assert direction*diff > 2*se
        print(f"{file}：RMSE(K=2) − RMSE(K=8) = {diff:.6f}，差的 MCSE = {se:.6f}")

    for name,first in [("low_detect",None),("all_zero",None),("two_A",1),("perfect",None)]:
        h=read_histories(ROOT/"examples"/(name+".csv"),first)
        s=summarize(h)
        model=fit(s)
        interval=profile_support(s,model)
        for key in ("lower","upper"):
            edge=interval[key]
            val=independent_profile(h,edge)-model["ll"]
            if 0<edge<1: assert abs(val+1)<1e-8,(edge,val)
            else: assert val>=-1-1e-8
        if name=="low_detect":
            assert interval["lower"]<1/30 and interval["upper"]>.20
        if name=="all_zero": assert interval["lower"]==0 and interval["upper"]==1
        if first==1: assert interval["upper"]==1
        print(f"{name} 支持范围 {interval['lower']:.6f} 至 {interval['upper']:.6f}，用原始有序概率独立核对端点。")


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("results",type=Path,nargs="?",default=ROOT/"results")
    verify(arg.parse_args().results)

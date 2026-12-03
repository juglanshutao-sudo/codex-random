"""Inspect effective sample yield and precision for a measured condition."""
import argparse
import csv
import math
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TC=2/math.log1p(math.sqrt(2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,help="choose a specific analyzed study; default uses the long critical run where available")
    p.add_argument("--size",type=int,default=24)
    p.add_argument("--temperature",default="tc",help="tc or a measured numerical temperature")
    p.add_argument("--observable",choices=["energy","abs_m"],default="abs_m")
    p.add_argument("--budget",type=int,default=1000000,help="total neighbor slots available")
    p.add_argument("--target-se",type=float,default=.01)
    p.add_argument("--include-warmup",action="store_true",help="subtract the mean cost of one recorded warm-up")
    a=p.parse_args()
    try:
        t=TC if a.temperature.lower()=="tc" else float(a.temperature)
        if a.budget<=0 or not math.isfinite(a.target_se) or a.target_se<=0:
            raise ValueError("budget and target-se must be finite and positive")
        if a.results is None:
            long_critical = a.size == 24 and math.isclose(t,TC,rel_tol=1e-6)
            a.results = ROOT/"evidence"/("long-results" if long_critical else "results")
        with (a.results/"cost.csv").open() as f:
            rows=[r for r in csv.DictReader(f) if int(r["L"])==a.size and math.isclose(t,float(r["T"]),rel_tol=1e-6) and r["observation"]==a.observable]
        if not rows:
            raise ValueError("no measured row for chosen size or temperature; simulate this grid or select one in cost.csv")
        with (a.results/"chains.csv").open() as f:
            chains=[r for r in csv.DictReader(f) if int(r["L"])==a.size and math.isclose(t,float(r["T"]),rel_tol=1e-6)]
        with (a.results/"scales.csv").open() as file:
            scales = [r for r in csv.DictReader(file) if r["length"]=="full" and
                      int(r["L"])==a.size and math.isclose(t,float(r["T"]),rel_tol=1e-6)
                      and r["obs"]==a.observable]
        mode="including one mean warm-up" if a.include_warmup else "production only"
        print(f"L={a.size} T={t:.6f} {a.observable}; {a.budget:,} neighbor slots ({mode})")
        print(f"{'method':<8} {'warm slots':>11} {'usable slots':>13} {'ESS':>10} {'MCSE':>10} {'slots for target SE':>20}")
        sensitivity=[]
        for r in rows:
            method=r["method"]
            warm=round(statistics.mean(int(c["warm_slots"]) for c in chains if c["method"]==method))
            charge=warm if a.include_warmup else 0
            usable=max(0,a.budget-charge)
            cost=float(r["slots_per_ess"])
            s2=float(r["marginal_variance"])
            width=int(r["batch_width"])
            neighbors=[usable/float(z["slots_per_ess"]) for z in scales
                       if z["method"]==method and width//2<=int(z["batch_width"])<=width*2]
            sensitivity.append(f"  {method}: {min(neighbors):.2f} to {max(neighbors):.2f} ESS")
            ess=usable/cost
            se=f"{math.sqrt(s2/ess):.5f}" if ess else "n/a"
            target=charge+math.ceil(cost*s2/a.target_se**2)
            print(f"{method:<8} {warm:>11,} {usable:>13,} {ess:>10.2f} {se:>10} {target:>20,}")
        print(f"Study: {a.results.name}; primary batch width {width}. Sensitivity across available half/double widths:")
        print("\n".join(sensitivity))
        print(f"Target SE = {a.target_se:g}. Values are asymptotic estimates for one chain.")
    except (OSError,ValueError,KeyError) as error:
        p.exit(2,f"error: {error}\n")


if __name__=="__main__":
    main()

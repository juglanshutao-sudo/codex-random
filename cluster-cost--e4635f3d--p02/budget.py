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
    p.add_argument("--results",type=Path,default=ROOT/"evidence"/"results")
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
        with (a.results/"cost.csv").open() as f:
            rows=[r for r in csv.DictReader(f) if int(r["L"])==a.size and math.isclose(t,float(r["T"]),rel_tol=1e-6) and r["observation"]==a.observable]
        if not rows:
            raise ValueError("no measured row for chosen size or temperature; simulate this grid or select one in cost.csv")
        with (a.results/"chains.csv").open() as f:
            chains=[r for r in csv.DictReader(f) if int(r["L"])==a.size and math.isclose(t,float(r["T"]),rel_tol=1e-6)]
        mode="including one mean warm-up" if a.include_warmup else "production only"
        print(f"L={a.size} T={t:.6f} {a.observable}; {a.budget:,} neighbor slots ({mode})")
        print(f"{'method':<8} {'warm slots':>11} {'usable slots':>13} {'ESS':>10} {'MCSE':>10} {'slots for target SE':>20}")
        for r in rows:
            method=r["method"]
            warm=round(statistics.mean(int(c["warm_slots"]) for c in chains if c["method"]==method))
            charge=warm if a.include_warmup else 0
            usable=max(0,a.budget-charge)
            cost=float(r["slots_per_ess"])
            # Recover marginal variance from the saved precision-independent data.
            with (a.results/"chain_errors.csv").open() as f:
                s2=statistics.mean(float(c["marginal_sd"])**2 for c in csv.DictReader(f)
                        if c["method"]==method and c["obs"]==a.observable and int(c["L"])==a.size and math.isclose(t,float(c["T"]),rel_tol=1e-6))
            ess=usable/cost
            se=f"{math.sqrt(s2/ess):.5f}" if ess else "n/a"
            target=charge+math.ceil(cost*s2/a.target_se**2)
            print(f"{method:<8} {warm:>11,} {usable:>13,} {ess:>10.2f} {se:>10} {target:>20,}")
        print(f"Target SE = {a.target_se:g}. Values are asymptotic estimates for one chain.")
    except (OSError,ValueError,KeyError) as error:
        p.exit(2,f"error: {error}\n")


if __name__=="__main__":
    main()

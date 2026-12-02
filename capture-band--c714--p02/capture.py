"""Run the coverage experiment and export CSV data. See README.md for examples."""
import argparse
import csv
import json
from fractions import Fraction
from math import fsum, sqrt
from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory

from intervals import Conditional, FiniteLaw, binomial_weights, score_contains, simulated_tables


GRID = "0 .001 .01 .025 .05 .1 .125 .25 .5 .75 .875 .9 .95 .975 .99 .999 1".split()
COVERAGE = ["n","p","method","B","coverage","expected_width","finite_minus_ideal",
            "mc_minus_finite","mcse_coverage","mcse_width"]
SAMPLES = ["n","B","run","x","lower_count","upper_count"]
WITNESSES = ["n","p","x","mass","ideal_lower_count","ideal_upper_count","ideal_covers",
             "wilson_lower","wilson_upper","wilson_covers"]


def probability(text):
    try:
        value = Fraction(text)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("provide a decimal or fraction") from error
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError("probability must be in [0,1]")
    return value


def unique(values):
    return list(dict.fromkeys(values))


def study(args, path, coverage, samples, witnesses):
    for n in args.n:
        conditions = [Conditional.build(n,x,args.level) for x in range(n+1)]
        by_p = {}
        for p in args.p:
            weights = [w / p.denominator**n for w in binomial_weights(n,p)]
            cover = []
            score_cover = []
            for c, w in zip(conditions, weights):
                hit = c.low <= n*p <= c.high
                s_hit = score_contains(n,c.x,p,args.level)
                cover.append(w*hit)
                score_cover.append(w*s_hit)
                witnesses.writerow([n,str(p),c.x,w,c.low,c.high,int(hit),*c.score,int(s_hit)])
            ideal = fsum(cover)
            by_p[p] = (weights, ideal)
            width = fsum(w*(c.high-c.low)/n for w,c in zip(weights, conditions))
            score_width = fsum(w*(c.score[1]-c.score[0]) for w,c in zip(weights,conditions))
            coverage.writerow([n,str(p),"ideal-bootstrap","",ideal,width,"","","",""])
            coverage.writerow([n,str(p),"wilson","",fsum(score_cover),score_width,"","","",""])
        for b in args.b:
            laws = [FiniteLaw(c,b,args.level) for c in conditions]
            simulated = simulated_tables(conditions,b,args.runs,args.level,args.seed)
            for run, sample in enumerate(simulated, start=1):
                samples.writerows([n,b,run,x,*span] for x,span in enumerate(sample))
            for p, (weights, ideal) in by_p.items():
                exact_b = fsum(w*law.covers(p) for w,law in zip(weights,laws))
                width_b = fsum(w*law.width for w,law in zip(weights,laws))
                coverage.writerow([n,str(p),"finite-bootstrap",b,exact_b,width_b,exact_b-ideal,"","",""])
                target = n*p
                hits = [fsum(w for w,(lo,hi) in zip(weights,s) if lo <= target <= hi)
                        for s in simulated]
                widths = [fsum(w*(hi-lo)/n for w,(lo,hi) in zip(weights,s)) for s in simulated]
                estimate = mean(hits)
                coverage.writerow([n,str(p),"simulation",b,estimate,mean(widths),"",
                                   estimate-exact_b,stdev(hits)/sqrt(args.runs),stdev(widths)/sqrt(args.runs)])
    manifest = {"n":args.n,"p":[str(p) for p in args.p],"B":args.b,"runs":args.runs,
                "level":str(args.level),"seed":args.seed,"quantiles":"inverse-CDF (type 1)",
                "outer":"enumerated binomial counts","run_numbering":"one-based"}
    (path/"settings.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n",type=int,nargs="+",default=[8,20],help="sample sizes, 1–100")
    parser.add_argument("--p",type=probability,nargs="+",default=list(map(Fraction,GRID)),
                        help="true proportions, decimal or fraction")
    parser.add_argument("--b",type=int,nargs="+",default=[19,199],help="inner resamples per interval, 1–5000")
    parser.add_argument("--runs",type=int,default=96,help="independent Monte Carlo repeats, 2–5000")
    parser.add_argument("--seed",type=int,default=71402)
    parser.add_argument("--level",type=probability,default=Fraction(95,100),help="confidence, .01–.9999")
    parser.add_argument("--out",type=Path,required=True,help="new results directory")
    args = parser.parse_args()
    args.n,args.p,args.b = map(unique,(args.n,args.p,args.b))
    if not all(1 <= n <= 100 for n in args.n) or not all(1 <= b <= 5000 for b in args.b):
        parser.error("n must be 1–100 and B must be 1–5000")
    if not 2 <= args.runs <= 5000 or not Fraction(".01") <= args.level <= Fraction(".9999"):
        parser.error("runs must be 2–5000 and level must be .01–.9999")
    dest = args.out
    if dest.exists():
        parser.error(f"output directory already exists: {dest}")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dest.parent,prefix=".capture-") as temp:
        path = Path(temp)/"results"
        path.mkdir()
        with (path/"coverage.csv").open("w",newline="",encoding="utf-8") as cf, \
             (path/"resamples.csv").open("w",newline="",encoding="utf-8") as sf, \
             (path/"witnesses.csv").open("w",newline="",encoding="utf-8") as wf:
            writers = [csv.writer(f) for f in (cf,sf,wf)]
            for writer, header in zip(writers,(COVERAGE,SAMPLES,WITNESSES)):
                writer.writerow(header)
            study(args,path,*writers)
        path.rename(dest)
    print(f"Wrote coverage.csv, resamples.csv, witnesses.csv and settings.json in {dest}")

if __name__ == "__main__":
    main()

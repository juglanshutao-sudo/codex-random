"""Reconstruct exported coverage, width and simulation errors from the CSVs."""
import argparse
import csv
import json
from bisect import bisect_left
from fractions import Fraction
from itertools import accumulate
from math import ceil, comb, floor, fsum, isclose, isfinite, sqrt
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import binom


def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(value, expected, label):
    if not isfinite(float(value)) or not isclose(float(value), expected, rel_tol=2e-12, abs_tol=2e-14):
        raise ValueError(f"{label}: observed {value}, recomputed {expected}")


def unique_map(rows, key):
    out = {}
    for row in rows:
        index = key(row)
        if index in out:
            raise ValueError(f"duplicate row {index}")
        out[index] = row
    return out


def reference_laws(n, level, sizes):
    """Build order-statistic CDFs via SciPy's binomial survival function."""
    quantile = (1-Fraction(level))/2
    ideal = []
    laws = {b:[] for b in sizes}
    for x in range(n+1):
        p = Fraction(x,n)
        cdf = list(accumulate(comb(n,j)*p**j*(1-p)**(n-j) for j in range(n+1)))
        ideal.append((bisect_left(cdf,quantile),bisect_left(cdf,1-quantile)))
        cdf = [float(q) for q in cdf]
        for b in sizes:
            lower = [0.,*binom.sf(ceil(b*quantile)-1,b,cdf)]
            upper = [0.,*binom.sf(ceil(b*(1-quantile))-1,b,cdf)]
            width = fsum(l-u for l,u in zip(lower,upper))/n
            laws[b].append((lower,upper,width))
    return ideal,laws


def audit(path):
    cfg = json.loads((path/"settings.json").read_text())
    witnesses = unique_map(records(path/"witnesses.csv"),lambda r:(int(r["n"]),r["p"],int(r["x"])))
    samples = unique_map(records(path/"resamples.csv"),lambda r:(int(r["n"]),int(r["B"]),int(r["run"]),int(r["x"])))
    summary = unique_map(records(path/"coverage.csv"),lambda r:(int(r["n"]),r["p"],r["method"],r["B"]))
    counted = (len(witnesses),len(samples),len(summary))
    nruns = cfg["runs"]
    for n in cfg["n"]:
        bounds,laws = reference_laws(n,cfg["level"],cfg["B"])
        # Convert count endpoints to a dense array indexed by replicate and x.
        random_intervals = {}
        for b in cfg["B"]:
            tables = []
            for run in range(1,nruns+1):
                table = []
                for x in range(n+1):
                    row = samples.pop((n,b,run,x))
                    lo,hi = int(row["lower_count"]),int(row["upper_count"])
                    if not 0 <= lo <= hi <= n or (x in (0,n) and (lo,hi) != (x,x)):
                        raise ValueError(f"invalid resample endpoint at n={n}, B={b}, run={run}, x={x}")
                    table.append((lo,hi))
                tables.append(table)
            random_intervals[b] = tables
        for ptext in cfg["p"]:
            p = Fraction(ptext)
            mass = []
            ideal_terms, score_terms, ideal_width, score_width = [], [], [], []
            for x in range(n+1):
                row = witnesses.pop((n,ptext,x))
                w = float(comb(n,x)*p**x*(1-p)**(n-x))
                mass.append(w)
                lo,hi = int(row["ideal_lower_count"]),int(row["ideal_upper_count"])
                sl,su = float(row["wilson_lower"]),float(row["wilson_upper"])
                if not 0 <= lo <= hi <= n or not 0 <= sl <= su <= 1:
                    raise ValueError(f"invalid witness interval at n={n}, p={p}, x={x}")
                if (lo,hi) != bounds[x]:
                    raise ValueError(f"incorrect ideal endpoints at n={n}, x={x}")
                check(row["mass"],w,"outer mass")
                hit = lo <= n*p <= hi
                check(row["ideal_covers"],hit,"ideal inclusion")
                # The CSV carries rounded Wilson endpoints. Near an endpoint
                # the exported flag is authoritative for rational true p.
                score_hit = int(row["wilson_covers"])
                if score_hit not in (0,1):
                    raise ValueError("invalid Wilson inclusion flag")
                if min(abs(float(p)-sl),abs(float(p)-su)) > 5e-15:
                    check(score_hit,sl<=float(p)<=su,"Wilson inclusion")
                ideal_terms.append(w*hit)
                score_terms.append(w*score_hit)
                ideal_width.append(w*(hi-lo)/n)
                score_width.append(w*(su-sl))
            check(fsum(mass),1,"total mass")
            ideal = fsum(ideal_terms)
            for method,cover,width in [("ideal-bootstrap",ideal,fsum(ideal_width)),
                                       ("wilson",fsum(score_terms),fsum(score_width))]:
                row = summary.pop((n,ptext,method,""))
                check(row["coverage"],cover,method+" coverage")
                check(row["expected_width"],width,method+" width")
            for b, tables in random_intervals.items():
                exact = summary.pop((n,ptext,"finite-bootstrap",str(b)))
                finite = float(exact["coverage"])
                if not 0 <= finite <= 1+1e-14 or not 0 <= float(exact["expected_width"]) <= 1+1e-14:
                    raise ValueError("finite-B summary outside probability or width domain")
                reference = fsum(w*(l[floor(n*p)+1]-u[ceil(n*p)])
                                 for w,(l,u,_) in zip(mass,laws[b]))
                reference_width = fsum(w*d for w,(_,_,d) in zip(mass,laws[b]))
                check(finite,reference,"finite-B coverage")
                check(exact["expected_width"],reference_width,"finite-B width")
                check(exact["finite_minus_ideal"],finite-ideal,"finite-B difference")
                hits = [sum(w*(l<=n*p<=u) for w,(l,u) in zip(mass,table)) for table in tables]
                widths = [sum(w*(u-l)/n for w,(l,u) in zip(mass,table)) for table in tables]
                row = summary.pop((n,ptext,"simulation",str(b)))
                for key, value in [("coverage",mean(hits)),("expected_width",mean(widths)),
                                   ("mcse_coverage",stdev(hits)/sqrt(nruns)),
                                   ("mcse_width",stdev(widths)/sqrt(nruns)),
                                   ("mc_minus_finite",mean(hits)-finite)]:
                    check(row[key],value,key)
    if witnesses or samples or summary:
        raise ValueError("CSV contains rows outside settings.json")
    return counted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories",type=Path,nargs="+")
    args = parser.parse_args()
    try:
        for path in args.directories:
            counts = audit(path)
            print(f"{path}: reconstructed {counts[2]} summaries using {counts[0]} witnesses and {counts[1]} resampled intervals.")
    except (OSError,ValueError,KeyError) as exc:
        parser.exit(1,f"Audit failed: {exc}\n")


if __name__ == "__main__":
    main()

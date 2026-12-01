"""Reproduce the paired Monte Carlo risk study or inspect a single sample."""
import argparse
import csv
import json
import math
import platform
from pathlib import Path
from statistics import NormalDist

import numpy as np
from gini import LAWS, METHODS, estimate, fraction, truth, explain_deletions

SIZES = (8, 32, 128)
SEED = 20261201
REPEATS = 12000


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def generate_samples(rng_income, rng_zero, law, n, count):
    family, param, p_zero = law
    if family == "lognormal":
        x = rng_income.lognormal(0., param, size=(count,n))
    else:
        x = 1 + rng_income.pareto(param, size=(count,n))
    if p_zero:
        x[rng_zero.random(x.shape) < p_zero] = 0.
    return x


def cell_data(law_index, law, n, repeats, seed):
    seq = np.random.SeedSequence([seed, law_index, n])
    rng_income, rng_zero = (np.random.default_rng(s) for s in seq.spawn(2))
    rows = []
    for start in range(0, repeats, 256):
        x = generate_samples(rng_income, rng_zero, law, n, min(repeats-start,256))
        y = estimate(x)
        max_share = fraction(x.max(axis=1),x.sum(axis=1))
        rows.append(np.column_stack((y, (x>0).sum(axis=1), max_share)))
    return np.concatenate(rows)


def mean_interval(x, z=1.95996398454):
    avg = x.mean()
    se = x.std(ddof=1)/math.sqrt(len(x))
    return float(avg), float(se), float(avg-z*se), float(avg+z*se)


def risk(cell, subgroup, y, target):
    result = []
    for i, method in enumerate(METHODS):
        errors = y[:,i]-target
        bias, bias_se, _, _ = mean_interval(errors)
        result.append(dict(**cell,group=subgroup,method=method,count=len(y),truth=target,
                           bias=bias,bias_mcse=bias_se,rmse=float(np.sqrt(np.mean(errors**2))),
                           p90_abs=float(np.quantile(abs(errors),.90)),
                           outside_rate=float(np.mean((y[:,i]<-1e-12)|(y[:,i]>1+1e-12)))))
    return result


def paired(cell, group, y, target):
    """MSE differences use exactly the same observations on each side."""
    output = []
    err2 = (y-target)**2
    for first,second in ((1,0),(2,0),(2,1)):
        avg,se,lo,hi = mean_interval(err2[:,first]-err2[:,second])
        output.append(dict(**cell,group=group,method=METHODS[first],reference=METHODS[second],
                           count=len(y),delta_mse=avg,paired_mcse=se,lower95=lo,upper95=hi))
    return output


def abs_bounds(lower, upper):
    bottom = 0. if lower <= 0 <= upper else min(abs(lower),abs(upper))
    return bottom, max(abs(lower),abs(upper))


def abs_bias_margin(errors, method, fraction_raw, z):
    # Combine simultaneous intervals for the two means, retaining coverage near zero bias.
    a, b = errors[:,method], errors[:,0]
    alo,ahi = abs_bounds(*mean_interval(a,z)[2:])
    blo,bhi = abs_bounds(*mean_interval(b,z)[2:])
    return (float(abs(a.mean())-fraction_raw*abs(b.mean())), alo-fraction_raw*bhi, ahi-fraction_raw*blo)


def verdict(*conditions):
    if any(lower > 0 for _,lower,_ in conditions):
        return "refuted"
    if all(upper < 0 for _,_,upper in conditions):
        return "supported"
    return "uncertain"


def hypotheses(raw):
    errors = raw["LN05_n8"][:,:3] - truth(*LAWS["LN05"])
    z2 = NormalDist().inv_cdf(1-.05/(2*2))
    h1 = abs_bias_margin(errors,1,.5,z2)
    # Orient all margins so negative values support a prediction.
    e2 = raw["P125_n32"][:,2] - truth(*LAWS["P125"]) + .03
    b,_,l,h = mean_interval(e2)
    h2 = (b,l,h)
    z3 = NormalDist().inv_cdf(1-.05/(2*3))
    h3_bias = abs_bias_margin(errors,2,1.,z3)
    avg,_,lower,upper = mean_interval(errors[:,0]**2-errors[:,2]**2,z3)
    h3_mse = (avg,lower,upper)
    return {
        "H1": dict(status=verdict(h1), abs_scaled_bias_minus_half_abs_raw=h1),
        "H2": dict(status=verdict(h2), jack_bias_plus_003=h2),
        "H3": dict(status=verdict(h3_bias,h3_mse), abs_jack_bias_minus_abs_raw=h3_bias,
                   plugin_mse_minus_jack_mse=h3_mse),
    }


def run(out, repeats, seed):
    out.mkdir(parents=True, exist_ok=True)
    summaries, pairs, support, raw = [], [], [], {}
    for i,(name,law) in enumerate(LAWS.items()):
        for n in SIZES:
            data = cell_data(i,law,n,repeats,seed)
            raw[f"{name}_n{n}"] = data
            y, count, share = data[:,:3], data[:,3], data[:,4]
            both = count>=2
            target = truth(*law)
            cell = dict(law=name,n=n)
            p = law[2]
            support.append(dict(**cell,total=repeats,all_zero=int(sum(count==0)),
                                one_positive=int(sum(count==1)),primary=int(sum(both)),
                                expected_all_zero=p**n,expected_one_positive=n*(1-p)*p**(n-1)))
            groups = {"primary":both, "zero_convention": np.ones(len(y),dtype=bool)}
            if law[0] == "pareto":
                groups.update(max_share_below_half=both&(share<.5),max_share_at_least_half=both&(share>=.5))
            for group,mask in groups.items():
                if mask.sum() >= 2:
                    summaries.extend(risk(cell,group,y[mask],target))
                    pairs.extend(paired(cell,group,y[mask],target))
            if p and (count>0).sum()>=2:
                # Primary/conditional estimates for simpler methods on their natural domain.
                summaries.extend(risk(cell,"positive_total",y[count>0],target)[:2])
    write_csv(out/"risk.csv",summaries)
    write_csv(out/"paired.csv",pairs)
    write_csv(out/"support.csv",support)
    np.savez_compressed(out/"replicates.npz",**raw)
    result = dict(seed=seed,repeats_per_cell=repeats,sizes=SIZES,law_order=list(LAWS),
                  draws=repeats*len(LAWS)*len(SIZES),python=platform.python_version(),
                  numpy=np.__version__,raw_columns=[*METHODS,"positive_count","max_share"],
                  statistics=hypotheses(raw))
    (out/"run.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    study = commands.add_parser("run",help="compare six laws and three sample sizes")
    study.add_argument("--out",type=Path,default=Path("evidence/canonical"))
    study.add_argument("--repeats",type=int,default=REPEATS)
    study.add_argument("--seed",type=int,default=SEED)
    inspect = commands.add_parser("sample",help="study one row of household incomes")
    inspect.add_argument("values",nargs="+",type=float)
    inspect.add_argument("--influence", action="store_true",
                         help="include each household's delete-one estimate and pseudovalue")
    args = parser.parse_args()
    if args.command == "run":
        if args.repeats < 100 or args.seed<0:
            parser.error("use at least 100 repetitions per cell and a nonnegative seed")
        run(args.out,args.repeats,args.seed)
    else:
        x = np.array([args.values])
        try:
            y = estimate(x)[0]
        except ValueError as err:
            parser.error(str(err))
        count = int((x>0).sum())
        report = dict(positive_count=count,primary_comparable=count>=2,
                   ordinary={m:(float(v) if count >= (2 if m=="jackknife" else 1) else None)
                             for m,v in zip(METHODS,y)},
                   all_zero_equals_zero={m:float(v) for m,v in zip(METHODS,y)})
        if args.influence:
            report["households"] = explain_deletions(args.values)
        print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()

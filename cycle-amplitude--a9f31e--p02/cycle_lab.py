"""Inspect a measured history or reproduce the registered resolution experiment."""
import argparse
import csv
import gzip
import io
import json
import math
import os
import random
import tempfile
from collections import defaultdict
from contextlib import ExitStack
from decimal import Decimal as D, DecimalException, localcontext
from fractions import Fraction
from pathlib import Path
from statistics import median

from rainflow_core import extract, measured, proxy

CONDITIONS = ("two-tone", "overloads", "drifting")
STEPS = list(map(D, ("0", ".25", "1", "2", "5", "10")))
POWERS = (3,5,8)


def history(case, seed):
    """Synthetic MPa traces with deterministic per-condition random streams."""
    rng = random.Random(1000 * CONDITIONS.index(case) + seed)
    phases = [rng.uniform(-math.pi,math.pi) for _ in range(3)]
    shocks = rng.sample(range(20,485),6)
    for i in range(512):
        carrier = math.sin(i*2*math.pi/41 + phases[0])
        ripple = math.sin(i*2*math.pi/9 + phases[1])
        drift = math.sin(i*2*math.pi/418 + phases[2])
        if case == "two-tone":
            load = 18*carrier + 4*ripple + rng.gauss(0,.8)
        elif case == "overloads":
            pulse = sum(35*math.exp(-((i-s)/3)**2) for s in shocks)
            load = 8*carrier + 2*ripple + pulse + rng.gauss(0,.5)
        else:
            load = 16*drift + 1.8*carrier + .7*ripple + rng.gauss(0,.45)
        yield D(f"{load:.6f}")


def table(path, names, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(names)
        writer.writerows(rows)


def ratio(value, base):
    return value/base if base else None


def cycle_stats(cycles):
    return (sum(c.count for c in cycles), sum(c.count == .5 for c in cycles))


def inspect(values, out, step, origin, width, powers):
    # Leave enough digits for differences, means, and amplitudes of exact input
    # decimals. This covers even a fine quantizer superimposed on a large offset.
    if not step.is_finite() or step < 0 or not origin.is_finite():
        raise ValueError("step must be nonnegative and origin finite")
    numbers = [*values, step, origin, width]
    upper = max(v.adjusted() for v in numbers)
    lower = min(v.as_tuple().exponent for v in numbers)
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, upper - lower + 5)
        _write_analysis(values, out, step, origin, width, powers)


def _write_analysis(values, out, step, origin, width, powers):
    metrics, rows, bins = [], [], defaultdict(float)
    ref = list(extract(values))
    quantized = list(measured(values, step, origin))
    table(out/"trace.csv", ["sample","raw_mpa","measured_mpa"], 
          ((i,x,y) for i,(x,y) in enumerate(zip(values,quantized))))
    for name, events in [("raw",ref),("measured",list(extract(quantized)))]:
        for c in events:
            rows.append((name, c.start, c.end, c.span, c.amplitude, c.mean, c.count))
            def lower(value):
                return (Fraction(value) // Fraction(width)) * width
            bins[(name,lower(c.span),lower(c.mean))] += c.count
        for m in powers:
            value = proxy(events,m)
            half = proxy([c for c in events if c.count == .5],m)
            metrics.append(dict(series=name, m=m, proxy=value, ratio_to_raw=ratio(value,proxy(ref,m)),
                                half_proxy_share=ratio(half,value), equivalent_cycles=cycle_stats(events)[0]))
    table(out/"cycles.csv",["series","start","end","range_mpa","amplitude_mpa","mean_mpa","count"],rows)
    table(out/"matrix.csv",["series","range_lower_mpa","mean_lower_mpa","count"],
          ((*key,v) for key,v in sorted(bins.items())))
    (out/"summary.json").write_text(json.dumps(dict(samples=len(values),step_mpa=str(step),
        origin_mpa=str(origin),matrix_bin_width_mpa=str(width),metrics=metrics),indent=2,
        allow_nan=False)+"\n",encoding="utf-8")


def experiment(out):
    trials, groups = [], defaultdict(list)
    fields = ["case","seed","step_mpa","m","equivalent_cycles","half_events","proxy","ratio_to_raw","half_proxy_share"]
    with ExitStack() as stack:
        raw = stack.enter_context((out/"histories.csv.gz").open("wb"))
        stream = stack.enter_context(gzip.GzipFile(fileobj=raw, filename="", mode="wb",mtime=0))
        writer = csv.writer(stack.enter_context(io.TextIOWrapper(stream,encoding="ascii",newline="")),lineterminator="\n")
        writer.writerow(["case","seed","sample","stress_mpa"])
        for case in CONDITIONS:
            for seed in range(24):
                values = list(history(case,seed))
                writer.writerows((case,seed,i,x) for i,x in enumerate(values))
                base = {}
                for step in STEPS:
                    events = list(extract(measured(values,step)))
                    count, half = cycle_stats(events)
                    for m in POWERS:
                        value = proxy(events,m)
                        if not step:
                            base[m] = value
                        rel = value/base[m]
                        half_share = ratio(proxy([c for c in events if c.count == .5],m),value)
                        trials.append((case,seed,str(step),m,count,half,value,rel,half_share))
                        groups[(case,step,m)].append(rel)
    table(out/"trials.csv",fields,trials)
    summary = []
    for key, ratios in groups.items():
        summary.append((*key,len(ratios),median(ratios),min(ratios),max(ratios),
                        sum(abs(r-1) <= .05 for r in ratios),
                        sum(r < .99 for r in ratios),sum(r > 1.01 for r in ratios)))
    table(out/"summary.csv",["case","step_mpa","m","n","median_ratio","min_ratio","max_ratio",
                             "within_5pct","under_by_1pct","over_by_1pct"],summary)
    h1 = {case: sum(abs(r-1)<=.05 for r in groups[(case,D(1),3)]) for case in CONDITIONS}
    h2 = {case: {"low":sum(r<.99 for r in groups[(case,D(5),5)]),
                 "high":sum(r>1.01 for r in groups[(case,D(5),5)])} for case in CONDITIONS}
    result = dict(h1_counts=h1,h1_supported=all(v>=22 for v in h1.values()),h2_counts=h2,
                  h2_supported=any(v["low"] and v["high"] for v in h2.values()))
    (out/"hypotheses.json").write_text(json.dumps(result,indent=2)+"\n")
    exemplar = out/"example"
    exemplar.mkdir()
    inspect(list(history("drifting",0)),exemplar,D(5),D(0),D(2),POWERS)


def read_trace(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or reader.fieldnames.count("stress_mpa") != 1:
            raise ValueError("expected one stress_mpa column in the input CSV header")
        values = []
        for line,row in enumerate(reader,2):
            try:
                value = D(row["stress_mpa"])
                if not value.is_finite():
                    raise ValueError
            except (DecimalException,TypeError,ValueError):
                raise ValueError(f"line {line} needs a finite stress_mpa") from None
            values.append(value)
    if not values:
        raise ValueError("input contains no samples")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode",required=True)
    count = subs.add_parser("count",help="analyze an ordered CSV with a stress_mpa column")
    count.add_argument("csv",type=Path)
    count.add_argument("--step",default="1",help="measurement spacing in MPa, zero bypasses")
    count.add_argument("--origin",default="0",help="quantizer origin in MPa")
    count.add_argument("--width",default="2",help="range and mean display bin width in MPa")
    for cmd in (count,subs.add_parser("experiment",help="reproduce the full 72-history experiment")):
        cmd.add_argument("--out",required=True,type=Path,help="new output directory")
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError("choose a new --out directory")
        if args.mode == "count":
            values = read_trace(args.csv)
            step,org,width = map(D,(args.step,args.origin,args.width))
            if not width.is_finite() or width<=0:
                raise ValueError("display bin width must be positive and finite")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as staging:
            product = Path(staging)/"product"
            product.mkdir()
            if args.mode == "count":
                inspect(values,product,step,org,width,POWERS)
            else:
                experiment(product)
            os.rename(product,args.out)
        print(args.out)
    except (ValueError,OSError,ArithmeticError) as error:
        parser.exit(2,f"error: {error}\n")


if __name__ == "__main__":
    main()

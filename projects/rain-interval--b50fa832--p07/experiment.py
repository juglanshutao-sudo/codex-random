"""Rebuild the predeclared synthetic experiment and paired storm bootstrap."""
from bisect import bisect_right
from collections import defaultdict
import csv
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import random
from statistics import mean

from rain import Gauge

OUT = Path(__file__).resolve().parent / "results"
METHODS = ("mid","uniform","terminal")


@dataclass
class Storm:
    times: list
    rates: list
    cumulative: list

    @classmethod
    def from_steps(cls, durations, rates_h):
        times, cumulative, rates = [F(0)], [F(0)], []
        for d,h in zip(durations,rates_h,strict=True):
            rates.append(F(h)/3600)
            times.append(times[-1]+d)
            cumulative.append(cumulative[-1]+rates[-1]*d)
        return cls(times,rates,cumulative)

    def rain_at(self, t):
        if not self.times[0] <= t <= self.times[-1]:
            raise ValueError("outside truth support")
        i=min(bisect_right(self.times,t)-1,len(self.rates)-1)
        return self.cumulative[i]+self.rates[i]*(t-self.times[i])

    def tips(self, q):
        # A threshold hit at an edge tips there, even if the next step is dry.
        threshold = q
        for i,r in enumerate(self.rates):
            while threshold <= self.cumulative[i+1]:
                yield self.times[i]+(threshold-self.cumulative[i])/r
                threshold += q


def sample(family, seed):
    rng=random.Random(seed + (200 if family=="drizzle" else 100))
    if family=="box":
        durations=[rng.randint(12,105) for _ in range(60)]
        rates=[rng.choice([24,40,64,80]) if j%3==1 else 0 for j in range(60)]
    else:
        durations=[rng.randint(12,75) for _ in range(90)]
        rates=[rng.choice([0,0,0,1,2,4,6,8]) for _ in durations]
    return Storm.from_steps(durations,rates)


def run(gauge, width, phase, storm):
    widths, errors, missed = [], [[],[],[]], 0
    for _,_,a,b,lo,hi,*estimates in gauge.grid(width,phase):
        actual=storm.rain_at(b)-storm.rain_at(a)
        missed += not lo <= actual <= hi
        widths.append(hi-lo)
        for vals,estimate in zip(errors,estimates):
            vals.append(abs(estimate-actual))
    return ([len(widths),missed,float(mean(widths))]
            +[float(mean(v)) for v in errors]+[float(max(v)) for v in errors])


def write(name, fields, rows):
    with (OUT/name).open("w",newline="",encoding="utf8") as fd:
        writer=csv.writer(fd,lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def bootstrap(paired):
    """Two-sided percentile bootstrap of storm means within family."""
    rng=random.Random(701)
    rows=[]
    for (family,comp),by_seed in sorted(paired.items()):
        storm_diffs=[mean(x) for x in by_seed.values()]
        means=sorted(mean(rng.choices(storm_diffs,k=len(storm_diffs))) for _ in range(1000))
        rows.append((family,comp,len(storm_diffs),mean(storm_diffs),means[24],means[974]))
    return rows


def stress():
    q=F(1,5)
    cases=[
        ("underestimated_cap",Storm.from_steps([120],[12]),(0,60,120),6),
        ("rounded_125s_to_120s",Storm.from_steps([125],[q*3600/125]),(0,120),12),
        ("missing_middle_tip",Storm.from_steps([120],[12]),(0,120),12),
    ]
    rows=[]
    for name,storm,tips,cap_h in cases:
        tips=tuple(map(F,tips))
        try:
            gauge=Gauge(tips,q,F(cap_h)/3600)
        except ValueError as err:
            rows.append((name,"rejected",str(err),"","",""))
            continue
        a,b=tips[0],tips[-1]
        lo,hi,*_=gauge.bounds(a,b)
        value=storm.rain_at(b)-storm.rain_at(a)
        rows.append((name,"covered" if lo<=value<=hi else "miss","full observed support",value,lo,hi))
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    rows, source_steps=[], []
    paired=defaultdict(lambda:defaultdict(list))
    summary=defaultdict(list)
    for family,seed in product(("box","drizzle"),range(8)):
        storm=sample(family,seed)
        source_steps.extend((family,seed,a,b,r*3600) for a,b,r in
                            zip(storm.times,storm.times[1:],storm.rates))
        for q in map(F,("0.1","0.2","0.5")):
            tips=tuple(storm.tips(q))
            for width,factor,shift in product((60,300,900),(F(1),F(3,2),F(3)),(0,1)):
                phase=F(shift*width,3)
                gauge=Gauge(tips,q,max(storm.rates)*factor)
                met=run(gauge,width,phase,storm)
                rows.append((family,seed,q,width,phase,factor,len(tips),*met))
                summary[family,factor].append(met)
                for j,comp in [(4,"uniform"),(5,"terminal")]:
                    paired[(family,"mid minus "+comp)][seed].append(met[3]-met[j])
    metrics=["bins","misses","mean_width_mm"]+[
        prefix+"_"+m+"_mm" for prefix in ["mae","max_error"] for m in METHODS]
    write("runs.csv",["family","seed","bucket_mm","width_s","phase_s","cap_factor","n_tips",*metrics],rows)
    write("storm-truth.csv",["family","seed","start_s","end_s","rate_mm_h"],source_steps)
    write("paired.csv",["family","mae_difference","n_storms","mean_mm","p025_mm","p975_mm"],bootstrap(paired))
    write("stress.csv",["case","status","detail","truth_mm","inf_mm","sup_mm"],stress())
    agg=[]
    for (family,k),runs in sorted(summary.items()):
        n=sum(r[0] for r in runs)
        out=[n,sum(r[1] for r in runs)]+[sum(r[j]*r[0] for r in runs)/n for j in range(2,6)]
        out.extend(max(r[j] for r in runs) for j in range(6,9))
        agg.append([family,k,*out])
    write("regimes.csv",["family","cap_factor",*metrics],agg)
    misses=sum(r[8] for r in rows)
    print(f"storms=16 grid_runs={len(rows)} bins={sum(r[7] for r in rows)} exact_coverage_failures={misses}")
    for name,status,*_ in stress():
        print(f"stress {name}: {status}")
    assert not misses


if __name__=="__main__":
    main()

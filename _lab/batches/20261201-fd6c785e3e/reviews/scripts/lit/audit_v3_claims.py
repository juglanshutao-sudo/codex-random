"""External claim checks for the frozen P01-P04 follow-ups; run on an archive root."""
import argparse
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import json
import math
from pathlib import Path
from statistics import NormalDist
import subprocess
import tempfile

import mpmath as mp
from scipy.special import ndtr

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("projects", type=Path)
root = cli.parse_args().projects.resolve()

# Independently enumerate the two feasible stratum contrasts at each corner.
p01 = root / "rate-reversal--fd6--p01"
mix = json.loads((p01 / "data/mix.json").read_text())
cut = F(7, 9)
assert list(map(F, mix["breakpoints"])) == [0, cut, 1]
for point in mix["at_breakpoints"]:
    t = F(point["t"])
    low_weight = (1 - t) / 2
    hard_weight = (1 + t) / 2
    corners = [low_weight*(x-F(4,5)) + hard_weight*F(1,10) for x in (0,1)]
    assert list(map(F, (point["lower"],point["upper"]))) == corners
assert [x["sign"] for x in mix["at_breakpoints"]] == ["abstain","abstain","positive"]
print("P01 bounds at 7/9", 0, F(1,9), "positive only for t > 7/9")

# Count Markov paths using integer weights and rational thresholds. Fair stationary marginal.
rows = csv.DictReader((root / "stopping-ledger--fd6--p02/evidence/dependence.csv").open())
for row in rows:
    rho = F(row["rho"])
    stay = (1 + rho)/2
    num, den = stay.as_integer_ratio()
    errors = []
    for method in ("cp", "mixture"):
        live = [[1, 0], [0, 1]]
        for n in range(1,101):
            if n >= 10:
                for k in range(n+1):
                    if method == "cp":
                        tail = sum(math.comb(n,j) for j in range(min(k,n-k)+1))
                        excluded = 40*tail < 2**n
                    else:
                        left = math.comb(2*k,k)*math.comb(2*(n-k),n-k)
                        right = 20*2**n*math.comb(n,k)
                        excluded = left > right
                    if excluded:
                        live[0][k] = live[1][k] = 0
            if n < 100:
                a,b = live
                live = [[num*x+(den-num)*y for x,y in zip(a,b)] + [0],
                        [0] + [(den-num)*x+num*y for x,y in zip(a,b)]]
        error = 1 - F(sum(map(sum,live)),2*den**99)
        assert abs(float(error)-float(row[method+"_ever"])) < 5e-15
        errors.append(float(error))
    print("P02 rho",rho,"exact Markov CP/mixture",*errors)

# For the stationary renewal process, the inter-detection transform is F(s)=r exp(-s)/(s+r exp(-s)).
# The first residual lifetime has transform r/(s+r exp(-s)). The count tail at m>=1 thus has
# Laplace transform r**m exp(-(m-1)s)/(s*(s+r exp(-s))**m). Expand in exp(-s)/s.
def renewal_count(rate, duration):
    t = int(duration)
    tails = [D(1)] + [D(0)]*(t+1)
    fact = 1
    for k in range(1,t+1):
        fact *= k
        term = (rate*(t-k+1))**k/fact
        choose = 1
        for m in range(1,k+1):
            tails[m] += (term if (k-m)%2==0 else -term)*choose
            choose = choose*(k-m)//m
    return [a-b for a,b in zip(tails,tails[1:])]

p03 = root/"counter-eclipse--fd6--p03/results"
mp.mp.dps = 100
with localcontext() as ctx:
    ctx.prec = 450
    high = D(str(-mp.lambertw(-mp.exp(-mp.mpf(".5"))/2,-1).real))
    cache = {}
    largest_relative_error = 0
    for row in csv.DictReader((p03/"design-risk.csv").open()):
        a = D(row["transmission"])
        for label, duration in (("filtered_only_risk",int(float(row["duration"]))),
                                ("split_risk",int(float(row["duration"])/2))):
            key = (a,duration)
            if key not in cache:
                pmfs = [renewal_count(a*x*(-a*x).exp(),duration) for x in (D(".5"),high)]
                cache[key] = sum(map(min,*pmfs))/2
            reference = cache[key]
            discrepancy = abs(D(row[label])-reference)/reference
            largest_relative_error = max(largest_relative_error,discrepancy)
    assert largest_relative_error < D("3e-15")
    print("P03 checked 24 nontrivial risks. Max relative discrepancy",float(largest_relative_error),
          "T1000,a=.35",float(cache[D(".35"),1000]))

# An independent piecewise integration. Split the phase circle at every entry/exit
# and evaluate exact and one-sided Gaussian bin masses. Each interval's mass has
# at most one interior maximum where the block of accepted bins is centered.
p04 = root/"disparity-horizon--fd6--p04"
pivot = F(NormalDist().inv_cdf(.975))
floating_critical = float(2*pivot)
steps = [.25,.5,1,1.37,2,4,6.7,math.nextafter(floating_critical,0),floating_critical,
         math.nextafter(floating_critical,math.inf)]
results = json.loads(subprocess.check_output(["python3","-B","horizon.py","phase-envelope",
                     "--steps",*map(str,steps)],cwd=p04))
largest = 0
for row in results:
    h = F(row["step_over_sigma"]); a = pivot
    if row["method"]=="expanded":
        a += h/2
    cuts = sorted({F(0),F(1),(-a/h)%1,(a/h)%1})
    def accepted(phase):
        return math.ceil(phase-a/h),math.floor(phase+a/h)
    def mass(phase,k,j):
        if k > j:
            return 0
        lo = float((k-phase-F(1,2))*h)
        hi = float((j-phase+F(1,2))*h)
        return float(ndtr(hi)-ndtr(lo))
    values = [mass(q,*accepted(q)) for q in cuts]
    zero = 0
    for l,r in zip(cuts,cuts[1:]):
        k,j = accepted((l+r)/2)
        values.extend(mass(q,k,j) for q in (l,r))
        center = F(k+j,2)
        if l < center < r:
            values.append(mass(center,k,j))
        if k>j:
            zero += r-l
    largest = max(largest,abs(min(values)-row["coverage_infimum"]),
                  abs(max(values)-row["coverage_maximum"]),abs(float(zero)-row["zero_coverage_phase_fraction"]))
    if row["method"]=="inverse" and abs(float(h)-floating_critical) < 2e-15:
        print("P04 around h=2c",float(h),min(values),max(values),float(zero))
assert largest < 4e-15
print("P04 20 exact phase partitions.", "Maximum error",largest)

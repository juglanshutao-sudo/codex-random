"""Sharp service bounds over all discrete lead-time laws with specified two moments."""
import argparse
import csv
import json
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from leadtail import convolve, moments, parse, service


def vertices(days, mu, second):
    """Vertices have at most three positive atoms (three equality constraints)."""
    found = set()
    for day in days:
        if mu == day and second == day**2:
            found.add(((day, Fraction(1)),))
    for x, y in combinations(days, 2):
        p = (y-mu)/(y-x)
        if 0 < p < 1 and p*x**2 + (1-p)*y**2 == second:
            found.add(((x,p),(y,1-p)))
    for triplet in combinations(days, 3):
        weights = []
        for x in triplet:
            y, z = [d for d in triplet if d != x]
            weights.append((second-(y+z)*mu+y*z)/((x-y)*(x-z)))
        if all(w > 0 for w in weights):
            found.add(tuple(zip(triplet, weights)))
    if not found:
        raise ValueError("no admissible lead-time law for the chosen support and moments")
    return sorted(found)


def interpolant(points):
    """Lagrange coefficients c0,c1,c2 for 1 to 3 distinct integer days."""
    result = [Fraction(), Fraction(), Fraction()]
    for x, value in points:
        coeff = [value]
        for y, _ in points:
            if x != y:
                numerator = [Fraction()]*(len(coeff)+1)
                for k, a in enumerate(coeff):
                    numerator[k] -= y*a/(x-y)
                    numerator[k+1] += a/(x-y)
                coeff = numerator
        for k, a in enumerate(coeff):
            result[k] += a
    return tuple(result)


def certificate(days, scores, value, mu, second, lower):
    # The polynomial minorant/majorant certifies the bound on *every* feasible PMF.
    for chosen in combinations(days, min(3,len(days))):
        a,b,c = interpolant([(x,scores[x]) for x in chosen])
        if a+b*mu+c*second != value:
            continue
        slack = [scores[x] - (a+b*x+c*x*x) for x in days]
        if (lower and min(slack) >= 0) or (not lower and max(slack) <= 0):
            return a,b,c
    raise ArithmeticError("missing dual certificate")


def witnesses(demand, days, mu, var):
    second = mu**2+var
    laws = vertices(days, mu, second)
    daily = {0: Fraction(1)}
    conditional = {}
    for day in range(max(days)+1):
        if day:
            daily = convolve(daily,demand)
        if day in days:
            conditional[day] = daily
    for r in range(max(days)*max(demand)+1):
        scores = {d:service(pmf,r) for d,pmf in conditional.items()}
        weighted = [(sum(w*scores[d] for d,w in law), law) for law in laws]
        for side,(value,law) in (("lower",min(weighted)),("upper",max(weighted))):
            coeff = certificate(days,scores,value,mu,second,lower=side=="lower")
            yield r,side,value," ".join(f"{d}={p}" for d,p in law),*coeff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path,help="new CSV file")
    parser.add_argument("--days",type=int,nargs=2,metavar=("MIN","MAX"),required=True)
    args=parser.parse_args()
    try:
        demand, leads, *_ = parse(json.loads(args.input.read_text()))
        lo,hi=args.days
        if lo<0 or lo>hi:
            raise ValueError("expected 0 <= MIN <= MAX")
        both = {moments(law) for law in leads.values()}
        if len(both) != 1:
            raise ValueError("both example suppliers must have identical lead-time moments")
        if any(min(law)<lo or max(law)>hi for law in leads.values()):
            raise ValueError("support must cover both example suppliers")
        mu,var = both.pop()
        rows=list(witnesses(demand,range(lo,hi+1),mu,var))
        with args.output.open("x",newline="",encoding="utf-8") as handle:
            writer=csv.writer(handle)
            writer.writerow(("stock","bound","service","witness_day_probability","c0","c1","c2"))
            writer.writerows(rows)
        print(f"{len(rows)//2} stock levels, each with two attaining distributions and two polynomial certificates.")
    except (OSError,ValueError,ZeroDivisionError) as exc:
        parser.exit(2,f"envelope: {exc}\n")


if __name__ == "__main__":
    main()

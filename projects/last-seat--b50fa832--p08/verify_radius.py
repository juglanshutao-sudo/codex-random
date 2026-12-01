"""Independently validate the transfer-radius and seat-change portion of a saved JSON audit."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from lastseat import inspect_csv


def feasible(population, allocation, house):
    """Check cutoff priorities without calling the allocator or transfer solver."""
    if any(type(n) is not int or n < 1 for n in allocation) or sum(allocation)!=house:
        return False
    next_seats=[]
    held=[]
    for i,(p,n) in enumerate(zip(population,allocation,strict=True)):
        next_seats.append((Fraction(p*p,n*(n+1)),-i))
        if n>1: held.append((Fraction(p*p,n*(n-1)),-i))
    return not held or max(next_seats)<=min(held)


def verify(names, population, report):
    house=report["house"]
    if not population or len(names)!=len(population) or any(type(n) is not int or n<1 for n in population):
        raise ValueError("expected a nonempty list of positive integer populations")
    if type(house) is not int or house<len(names) or report["tie_rule"]!="earlier input row":
        raise ValueError("unsupported house or tie rule")
    if set(report["seats"])!=set(names): raise ValueError("state roster differs")
    seats=[report["seats"][s] for s in names]
    if not feasible(population,seats,house): raise ValueError("invalid basal allocation")
    radius=report["radius"]
    if radius is not None and (type(radius) is not int or radius<1):
        raise ValueError("expected positive whole radius or null")
    routes=0
    for d,p in enumerate(population):
        amount=p-1 if radius is None else min(radius-1,p-1)
        for r in range(len(names)):
            if r==d: continue
            counts=list(population); counts[d]-=amount; counts[r]+=amount
            if not feasible(counts,seats,house):
                raise ValueError(f"baseline already changes on route {names[d]} → {names[r]} by {amount}")
            routes+=1
    if radius is None:
        if report["witness"] is not None: raise ValueError("unbounded result has a witness")
        return routes
    w=report["witness"]
    if not isinstance(w,dict) or type(w["people"]) is not int or w["people"]!=radius:
        raise ValueError("missing or inconsistent witness")
    d,r=names.index(w["donor"]),names.index(w["recipient"])
    if r==d or radius>=population[d]: raise ValueError("illegal witness transfer")
    result=seats.copy()
    for name,change in w["seat_changes"].items():
        i=names.index(name)
        if (len(change)!=2 or any(type(k) is not int for k in change)
                or change[0]!=seats[i] or change[1]==change[0]):
            raise ValueError("invalid seat change")
        result[i]=change[1]
    edited=list(population); edited[d]-=radius; edited[r]+=radius
    if result==seats or not feasible(edited,result,house): raise ValueError("invalid witness allocation")
    return routes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("population",type=Path);p.add_argument("audit",type=Path);args=p.parse_args()
    try:
        names,pop=inspect_csv(args.population)
        with args.audit.open(encoding="utf-8") as f: report=json.load(f)
        checked=verify(names,pop,report)
        print(f"Verified radius {report['radius']} for {len(names)} states across {checked} directions.")
    except (OSError,ValueError,KeyError,TypeError) as err:
        p.exit(2,f"verify-radius: {err}\n")

if __name__=="__main__":
    main()

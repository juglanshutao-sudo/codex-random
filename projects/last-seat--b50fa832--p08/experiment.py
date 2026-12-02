"""Reproduce the preregistered matrix. Standard library only."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
import gzip
from io import TextIOWrapper
from itertools import permutations, product
import json
from pathlib import Path
from random import Random

from lastseat import Frontier, allocate, inspect_csv


@lru_cache(maxsize=60000)
def oracle_seats(pop, house):
    extra = house-len(pop)
    priorities = [(Fraction(p*p, k*(k-1)), -i)
                  for i,p in enumerate(pop) for k in range(2, extra+2)]
    winners = sorted(priorities, reverse=True)[:extra]
    seats = [1]*len(pop)
    for _, neg in winners:
        seats[-neg] += 1
    return tuple(seats)


def oracle(pop, house):
    baseline = oracle_seats(pop, house)
    for t in range(1, max(pop)):
        for d,r in permutations(range(len(pop)), 2):
            if pop[d] <= t:
                continue
            changed = list(pop)
            changed[d] -= t
            changed[r] += t
            if oracle_seats(tuple(changed), house) != baseline:
                return t
    return None


def cases():
    for pop in product(range(2,19), repeat=3):
        for h in range(4,10):
            yield "grid", "", pop, h
    for seed in range(101,121):
        for n in range(4,11):
            for idx,family in enumerate(("equal","near","skew")):
                rng = Random(seed*1000 + n*10 + idx)
                level = rng.randint(2,18)
                if family == "equal":
                    pop = [level]*n
                elif family == "near":
                    pop = [level+rng.randint(-1,1) for _ in range(n)]
                else:
                    pop = [rng.randint(2,8) for _ in range(n)]
                    pop[rng.randrange(n)] = rng.randint(20,50)
                yield family, seed, tuple(pop), n+rng.randint(1,2*n)


def census_check():
    names, pop = inspect_csv(Path("data/census2020.csv"))
    with open("data/census2020.csv") as stream:
        expected = tuple(int(row["seats"]) for row in csv.DictReader(stream))
    reference_seats = allocate(pop, 435)
    if expected != reference_seats or sum(pop) != 331108434:
        raise AssertionError("Census Table 1 mismatch")
    extended_ledger = []
    allocate(pop, 445, extended_ledger)
    with open("data/published_priorities.csv") as stream:
        published = list(csv.DictReader(stream))
    max_error = Decimal(0)
    for (h,i,k,square), row in zip(extended_ledger, published, strict=True):
        if (h,names[i],k) != (int(row["house_rank"]),row["state"],int(row["state_seat"])):
            raise AssertionError(f"Census ledger mismatch at {h}")
        q = Fraction(square)
        unrounded = (Decimal(q.numerator)/Decimal(q.denominator)).sqrt()
        max_error = max(max_error, abs(unrounded-Decimal(row["priority"])))
    return dict(reference_states=len(expected), reference_ranks=len(published),
                ranks=[51,445], max_abs_published_priority_error=str(max_error))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    stats = defaultdict(Counter)
    hist = defaultdict(Counter)
    first = {}
    with (out/"cases.csv.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0,filename="") as packed:
            with TextIOWrapper(packed, encoding="utf-8", newline="") as stream:
                w = csv.writer(stream, lineterminator="\n")
                w.writerow(("family","seed","populations","house","exact","direct","adjacent",
                            "oracle","adjacent_outcome","donor","recipient","boundary_d","boundary_r"))
                for family,seed,pop,h in cases():
                    front = Frontier(pop,h)
                    routes = list(front.routes())
                    winner = min(((t,d,r) for d,r,t,_ in routes if t is not None),
                                 default=(None,None,None))
                    exact,d,r = winner
                    direct = min((t for *_,t in routes if t is not None), default=None)
                    bd,br = front.weakest[0], front.strongest[0]
                    adjacent = next((t for i,j,_,t in routes if (i,j)==(bd,br)), None)
                    gold = oracle(pop,h)
                    result = ("same_state" if bd == br else
                              "match" if adjacent == exact else
                              "unavailable" if adjacent is None else "overestimate")
                    st = stats[family]
                    st["cases"] += 1
                    st["oracle_mismatch"] += int(exact != gold)
                    st["direct_mismatch"] += int(direct != gold)
                    st[result] += 1
                    hist[family][str(exact)] += 1
                    if result != "match":
                        first.setdefault(family+"_"+result, dict(pop=pop,house=h,exact=exact,
                                                               adjacent=adjacent,route=[d,r],
                                                               boundary=[bd,br]))
                    w.writerow((family,seed," ".join(map(str,pop)),h,exact,direct,adjacent,
                                gold,result,d,r,bd,br))
    report = dict(census=census_check(), families=stats, radius_histogram=hist, examples=first)
    (out/"study.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(json.dumps(report["families"],sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    run(parser.parse_args().out)

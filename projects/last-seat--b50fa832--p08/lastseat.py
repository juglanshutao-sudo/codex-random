"""Exact sensitivity of a Huntington–Hill allocation to a single transfer."""
import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction
from heapq import heapify, heapreplace
import json
from pathlib import Path
import re


def validate(pop, house):
    if not pop or any(type(p) is not int or p < 1 for p in pop):
        raise ValueError("expected at least one state and strictly positive integer populations")
    if type(house) is not int or house < len(pop):
        raise ValueError("house must provide a guaranteed seat for every state")


def priority(p, k):
    """Squared priority for a state's k-th seat (k >= 2)."""
    return Fraction(p*p, k*(k-1))


def allocate(pop, house, ledger=None):
    validate(pop, house)
    seats = [1] * len(pop)
    heap = [(-priority(p, 2), i) for i, p in enumerate(pop)]
    heapify(heap)
    for rank in range(len(pop)+1, house+1):
        negative, i = heap[0]
        seats[i] += 1
        if ledger is not None:
            ledger.append((rank, i, seats[i], str(-negative)))
        heapreplace(heap, (-priority(pop[i], seats[i]+1), i))
    return tuple(seats)


def first_true(limit, predicate):
    if limit <= 0 or not predicate(limit):
        return None
    low, high = 0, limit
    while high-low > 1:
        mid = (low+high)//2
        if predicate(mid):
            high = mid
        else:
            low = mid
    return high


@dataclass(frozen=True)
class Crossing:
    """An excluded next seat overtakes an awarded last seat on a physical route."""
    loser: int
    challenger: int
    old_pop: int
    new_pop: int
    old_den: int
    new_den: int
    old_change: int
    new_change: int

    def wins(self, t):
        left = (self.new_pop + self.new_change*t)**2 * self.old_den
        right = (self.old_pop + self.old_change*t)**2 * self.new_den
        return left > right or (left == right and self.challenger < self.loser)


class Frontier:
    def __init__(self, pop, house):
        self.pop = tuple(pop)
        self.seats = allocate(pop, house)
        self.house = house
        held = [i for i,s in enumerate(self.seats) if s > 1]
        self.weakest = sorted(held, key=lambda i: (priority(pop[i], self.seats[i]), -i))
        self.strongest = sorted(range(len(pop)),
                                key=lambda i: (-priority(pop[i], self.seats[i]+1), i))

    def crossing(self, loser, challenger, d, r):
        k, n = self.seats[loser], self.seats[challenger]
        return Crossing(loser, challenger, self.pop[loser], self.pop[challenger],
                        k*(k-1), n*(n+1), -int(loser == d), int(challenger == r))

    def routes(self):
        """Yield d,r, earliest any-seat flip, earliest direct crossover."""
        for d, p in enumerate(self.pop):
            for r in range(len(self.pop)):
                if d == r:
                    continue
                entries = []
                direct = None
                if self.seats[d] > 1:
                    cross = self.crossing(d, r, d, r)
                    direct = first_true(p-1, cross.wins)
                    if direct is not None:
                        entries.append(direct)
                    other = next((i for i in self.strongest if i != r and i != d), None)
                    if other is not None:
                        entries.append(first_true(p-1, self.crossing(d, other, d, r).wins))
                other = next((i for i in self.weakest if i != r and i != d), None)
                if other is not None:
                    entries.append(first_true(p-1, self.crossing(other, r, d, r).wins))
                yield d, r, min((t for t in entries if t is not None), default=None), direct

    def addition(self):
        """Increase exactly one state's count. No donor."""
        candidates = []
        for r in range(len(self.pop)):
            w = next((i for i in self.weakest if i != r), None)
            if w is None:
                continue
            predicate = self.crossing(w, r, None, r).wins
            limit = 1
            while not predicate(limit):
                limit *= 2
            candidates.append((first_true(limit, predicate), r))
        return min(candidates, default=None)


def moved(pop, d, r, t):
    changed = list(pop)
    changed[d] -= t
    changed[r] += t
    return tuple(changed)


def inspect_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not rows.fieldnames or not {"state", "population"} <= set(rows.fieldnames):
            raise ValueError("CSV needs state and population headers")
        if len(rows.fieldnames) != len(set(rows.fieldnames)):
            raise ValueError("duplicate column header")
        names, pop = [], []
        for row in rows:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"line {rows.line_num}: wrong number of fields")
            name = row["state"].strip()
            value = row["population"].strip()
            if not name or name in names or not re.fullmatch(r"[0-9]+", value) or int(value) == 0:
                raise ValueError(f"line {rows.line_num}: need unique state and positive whole count")
            names.append(name)
            pop.append(int(value))
    return tuple(names), tuple(pop)


def certify(front, routes, radius):
    """Independently recheck the original allocation's frontiers at the lower bound."""
    for d,r,_,_ in routes:
        limit = front.pop[d]-1
        t = limit if radius is None else min(limit, radius-1)
        edited = moved(front.pop, d, r, t)
        held = [(priority(edited[i], k), -i) for i,k in enumerate(front.seats) if k > 1]
        nexts = [(priority(edited[i], k+1), -i) for i,k in enumerate(front.seats)]
        if held and max(nexts) > min(held):
            raise ArithmeticError(f"smaller transfer found on route {d}->{r} at {t}")
    return len(routes)


def audit(names, pop, house):
    front = Frontier(pop, house)
    routes = list(front.routes())
    optimum = min(((t,d,r) for d,r,t,_ in routes if t is not None), default=None)
    radius = optimum[0] if optimum else None
    report = dict(tie_rule="earlier input row", house=house,
                  seats=dict(zip(names, front.seats)), radius=radius,
                  certificate=dict(ordered_routes_checked=certify(front, routes, radius),
                                   tested_through=radius-1 if optimum else "each donor's capacity"),
                  witness=None)
    if optimum:
        _, d, r = optimum
        changed = moved(pop, d, r, radius)
        seats = allocate(changed, house)
        losses = [i for i in range(len(pop)) if seats[i] < front.seats[i]]
        gains = [i for i in range(len(pop)) if seats[i] > front.seats[i]]
        if not losses or not gains:
            raise ArithmeticError("witness did not change seats")
        w, c = losses[0], gains[0]
        k, n = front.seats[w], front.seats[c]+1
        report["witness"] = dict(donor=names[d], recipient=names[r], people=radius,
            seat_changes={names[i]:[front.seats[i],seats[i]] for i in losses+gains},
            compared_seats=[[names[w], k], [names[c], n]],
            squared_priorities={
                str(t): [str(priority(p[w], k)), str(priority(p[c], n))]
                for t in sorted({0, radius-1, radius}) if (p := moved(pop, d, r, t))
            })
    add = front.addition()
    report["addition_only"] = dict(people=add[0], state=names[add[1]]) if add else None
    if front.weakest:
        w, c = front.weakest[0], front.strongest[0]
        direct = next((direct for d,r,_,direct in routes if (d,r)==(w,c)), None)
        report["boundary_shortcut"] = dict(donor=names[w], recipient=names[c], people=direct)
    else:
        report["boundary_shortcut"] = None
    return report, routes


def write_rows(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="CSV with state,population; row order breaks ties")
    parser.add_argument("--house", type=int, required=True)
    parser.add_argument("--ledger", type=Path, help="write all non-guaranteed awards as CSV")
    parser.add_argument("--pairs", type=Path, help="write exact and direct thresholds per route as CSV")
    args = parser.parse_args()
    try:
        paths = [p.resolve() for p in (args.csv, args.ledger, args.pairs) if p]
        if len(paths) != len(set(paths)):
            raise ValueError("CSV input and output paths must be distinct")
        names, pop = inspect_csv(args.csv)
        report, routes = audit(names, pop, args.house)
        if args.ledger:
            ledger = []
            allocate(pop, args.house, ledger)
            write_rows(args.ledger, ("house_rank","state","state_seat","squared_priority"),
                       ((h,names[i],k,q) for h,i,k,q in ledger))
        if args.pairs:
            write_rows(args.pairs, ("donor","recipient","any_flip","direct_crossing"),
                       ((names[d],names[r],t,direct) for d,r,t,direct in routes))
        print(json.dumps(report, indent=2, ensure_ascii=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"lastseat: {error}\n")


if __name__ == "__main__":
    main()

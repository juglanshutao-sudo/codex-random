"""Independent finite census auditor. Does not import either production module."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import gzip
from itertools import combinations_with_replacement, product
import json
from math import gcd
from pathlib import Path


def oracle(weights):
    total = sum(weights)
    # Sort the entire global list of possible awards, comparing exact rationals.
    priority = sorted((Fraction(-(2 * s + 1), w), -i)
                      for i, w in enumerate(weights) for s in range(31))
    winners = [-entry[1] for entry in reversed(priority)]
    for h in range(3,32):
        numerator = [h*w for w in weights]
        floor = [n//total for n in numerator]
        # Minimize squared distance from quota over floor/ceiling allocations.
        candidates = []
        for bonus in product((0,1), repeat=3):
            seats = tuple(b+x for b,x in zip(bonus,floor))
            if sum(seats) == h:
                cost = sum((s*total-n)**2 for s,n in zip(seats,numerator))
                candidates.append((cost,tuple(-s for s in seats)))
        candidates.sort()
        cost, neg = candidates[0]
        hamilton = tuple(-s for s in neg)
        remainders = {n % total for n in numerator}
        multiple_optima = len(candidates) > 1 and candidates[1][0] == cost
        tie = "cutoff" if multiple_optima else ("other" if len(remainders) < 3 else "strict")
        yield hamilton, tuple(winners[:h].count(i) for i in range(3)), tie


def label_losers(old, new):
    return "".join("ABC"[i] for i in range(3) if old[i]>new[i])


def audit(directory):
    summary = json.loads((directory/"summary.json").read_text())
    witnesses = json.loads((directory/"first.json").read_text())
    totals = Counter()
    ratios = Counter()
    by_seats = defaultdict(Counter)
    seen = set()
    first = {}
    weights_list = sorted((w for w in combinations_with_replacement(range(1,49),3)
                           if 8<=sum(w)<=50), key=lambda w: (sum(w),w))
    with gzip.open(directory/"transitions.csv.gz", "rt") as stream:
        rows = iter(csv.DictReader(stream))
        for w in weights_list:
            ratio = tuple(x//gcd(*w) for x in w)
            unique = ratio not in seen
            seen.add(ratio)
            all_states = list(oracle(w))
            for h,(old,new) in enumerate(zip(all_states,all_states[1:]),3):
                row = next(rows)
                key = (*w,h)
                assert tuple(int(row[k]) for k in ("a","b","c","h")) == key, key
                for field, expected in zip(("H_before","H_after","W_before","W_after"),
                                           (old[0],new[0],old[1],new[1])):
                    assert tuple(map(int,row[field].split("/"))) == expected, (key,field)
                    assert sum(expected) == (h+int(field.endswith("after"))), (key,field)
                assert (row["tie_before"],row["tie_after"]) == (old[2],new[2]), key
                lh,lw = label_losers(old[0],new[0]), label_losers(old[1],new[1])
                assert (lh,lw) == (row["H_losers"],row["W_losers"]), key
                pair = (old[2],new[2])
                tie = "cutoff" if "cutoff" in pair else ("other" if "other" in pair else "strict")
                for counter in [totals,by_seats[h]] + ([ratios] if unique else []):
                    counter.update(transitions=1,Hamilton_losses=int(bool(lh)),Webster_losses=int(bool(lw)))
                    counter[tie+"_trials"] += 1
                    counter[tie+"_losses"] += bool(lh)
                if lh:
                    for kind in ("any",tie):
                        first.setdefault(kind, (w,h,old,new))
        assert next(rows,None) is None, "Unexpected extra rows"
    for k,v in (("raw",totals),("unique_ratios",ratios)):
        assert v == summary[k], k
    assert {str(h):dict(v) for h,v in by_seats.items()} == summary["by_initial_seats"]
    assert set(first) == set(witnesses)
    for k,(w,h,old,new) in first.items():
        cert = witnesses[k]
        assert list(w) == cert["weights"] and cert["Hamilton_losers"] == label_losers(old[0],new[0])
        for step,state,n in zip(cert["stages"],(old,new),(h,h+1)):
            assert step["h"] == n and step["denominator"] == sum(w)
            assert step["floors"] == [n*x//sum(w) for x in w]
            assert step["residues"] == [n*x%sum(w) for x in w]
            assert step["surplus"] == n-sum(step["floors"])
            assert (tuple(step["Hamilton"]),tuple(step["Webster"]),step["tie"]) == state
    assert summary["H1"] == ("strict" in first and sum(first["strict"][0]) <= 25 and totals["Webster_losses"] == 0)
    assert summary["H2"] == (totals["Hamilton_losses"] > 0 and 3*totals["strict_losses"] >= totals["Hamilton_losses"])
    print(f"Verified {len(weights_list)} triples, {len(seen)} ratios, {totals['transitions']} transitions, "
          f"{len(first)} minimum certificates and both hypothesis decisions.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable verification")
    parser = argparse.ArgumentParser(description="Independent exact census verification")
    parser.add_argument("directory", type=Path)
    audit(parser.parse_args().directory)

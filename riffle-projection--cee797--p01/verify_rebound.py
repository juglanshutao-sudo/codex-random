"""Reproduce the six-card rebound using physical packet transitions through round 12."""
from collections import Counter
import csv
from fractions import Fraction
from itertools import combinations, permutations
from math import factorial
from pathlib import Path

from riffle import experiment


def operations(n):
    # Conditional on the cut, all choices of slots for the left packet are equally likely.
    # Multiplying by its binomial cut probability gives one weight per choice.
    ops = Counter()
    for split in range(n+1):
        for left_slots in combinations(range(n), split):
            left, right = iter(range(split)), iter(range(split,n))
            ops[tuple(next(left) if j in left_slots else next(right) for j in range(n))] += 1
    return ops


def main():
    deck = "RBRRBR"
    n = len(deck)
    labels = list(permutations(range(n)))
    moves = operations(n)
    # Precompute transitions on the physical permutation chain; no descent formula is used.
    indices = {p:i for i,p in enumerate(labels)}
    transitions = [[(indices[tuple(p[j] for j in move)], weight) for move,weight in moves.items()]
                   for p in labels]
    hand_reds = [sum(deck[p[j]] == "R" for j in (0,2,4)) for p in labels]
    mass = [0] * len(labels)
    mass[indices[tuple(range(n))]] = 1
    tol = Fraction(1,140)
    run = experiment(deck, rules=("round",), rounds=12, tolerance=tol)
    output = Path(__file__).parent/"evidence/v3-physical-rebound.tsv"
    with output.open("w") as handle:
        data = csv.writer(handle, delimiter="\t", lineterminator="\n")
        data.writerow(["k","weight_1red","weight_2red","weight_3red","denominator",
                       "hand_tv","labeled_tv","within_hand","within_labeled"])
        for k,row in enumerate(run["rounds"]):
            denom = 64**k
            assert sum(mass) == denom
            hand = Counter()
            for reds, w in zip(hand_reds,mass):
                hand[reds] += w
            target = [Fraction(1,5),Fraction(3,5),Fraction(1,5)]
            tv = sum(abs(Fraction(hand[i],denom)-target[i-1]) for i in range(1,4))/2
            full = Fraction(sum(abs(w*factorial(n)-denom) for w in mass),2*factorial(n)*denom)
            assert str(tv) == row["layers"]["hands_round"]["tv"]
            assert str(full) == row["layers"]["labeled"]["tv"]
            data.writerow([k,hand[1],hand[2],hand[3],denom,str(tv),str(full),tv<=tol,full<=tol])
            if k < 12:
                nxt = [0] * len(labels)
                for i,w in enumerate(mass):
                    if w:
                        for dest,weight in transitions[i]:
                            nxt[dest] += w*weight
                mass = nxt
    assert run["first_above_after_crossing"]["hands_round"] == 2
    assert run["tail_certificates"]["hands_round"]["permanent_from"] == 3
    print("13 physical rounds indexed 0..12; hand and full-order TV matched at all 26 values.")


if __name__ == "__main__":
    main()

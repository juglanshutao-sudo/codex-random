"""Score each single-level rule by replaying every permutation; produce certificates."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import factorial
from pathlib import Path
from audit import write
from stop import solve


def evaluate(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, summary = [], []
    for n in range(1, 9):
        # The deck and its selected absolute rank do not depend on the reward cutoff k.
        distribution = {(s,a): Counter() for s in range(n) for a in range(1,n+1)}
        total = factorial(n)
        for deck in permutations(range(1,n+1)):
            ranks = [1 + sum(v < card for v in deck[:i]) for i,card in enumerate(deck)]
            for a in range(1,n+1):
                picked = deck[-1]
                distribution[n-1,a][picked] += 1
                for s in range(n-2,-1,-1):
                    if ranks[s] <= a:
                        picked = deck[s]
                    distribution[s,a][picked] += 1
        for k in range(1,n+1):
            model = solve(n,k)
            for (s,a), dist in distribution.items():
                wins = sum(count for rank,count in dist.items() if rank <= k)
                assert sum(dist.values()) == total
                assert Fraction(wins, total) == model.levels[s,a], (n,k,s,a)
                if a==1:
                    assert model.levels[s,a] == model.records[s]
                rows.append((n,k,s,a,wins,total))
            single = model.levels[model.best_levels[0]]
            record = max(model.records)
            assert model.optimal >= single >= record
            if (n,k)==(5,2):
                assert single==record==Fraction(41,60)
            if (n,k)==(6,3):
                assert (record,single,model.optimal)==(Fraction(19,24),Fraction(4,5),Fraction(17,20))
            summary.append((n,k,record,single,model.optimal,single-record,model.optimal-single,
                            '|'.join(f'{s},{a}' for s,a in model.best_levels)))
    write(out,'all-levels.csv','n k skipped cap hits permutations',rows)
    write(out,'attribution.csv','n k record single optimal single_minus_record optimal_minus_single winning_pairs',summary)
    print(f'{len(rows)} exact (N,k,s,a) cells, {len(summary)} attribution rows independently counted')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    evaluate(parser.parse_args().out)

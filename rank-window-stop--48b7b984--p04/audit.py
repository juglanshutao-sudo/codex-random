"""Independent permutation counts for every finite case through N=8."""
import argparse
import csv
from fractions import Fraction
from itertools import permutations
from math import factorial
from pathlib import Path
from stop import solve


def write(out, name, fields, rows):
    with (out/name).open("w",newline="",encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(fields.split())
        writer.writerows(rows)


def audit(out):
    out.mkdir(parents=True,exist_ok=True)
    states, results, thresholds = [], [], []
    for n in range(1,9):
        policies = {k:solve(n,k) for k in range(1,n+1)}
        canonical = {k:p.skips[0] for k,p in policies.items()}
        total = factorial(n)
        # Never use model reward formulas or the production rank generator to count.
        counts = {(t,r):[0]*(n+1) for t in range(1,n+1) for r in range(1,t+1)}
        runs = {k:[0]*n for k in policies}
        paired = {k:[0]*4 for k in policies}
        for deck in permutations(range(1,n+1)):
            ranks = [sorted(deck[:i+1]).index(card)+1 for i,card in enumerate(deck)]
            for t,(r,absolute) in enumerate(zip(ranks,deck), start=1):
                counts[t,r][absolute] += 1
            record_picks = [deck[next((i for i in range(s,n-1) if ranks[i]==1), n-1)] for s in range(n)]
            for k,p in policies.items():
                pick = next(i for i,r in enumerate(ranks) if r <= p.cutoff[i+1])
                for s,card in enumerate(record_picks):
                    runs[k][s] += card <= k
                dp_hit, record_hit = deck[pick]<=k, record_picks[canonical[k]]<=k
                paired[k][2*dp_hit + record_hit] += 1
        for k,p in policies.items():
            for (t,r), bucket in counts.items():
                hits, cases = sum(bucket[:k+1]),sum(bucket)
                assert Fraction(hits,cases)==p.rewards[t][r], (n,k,t,r)
                states.append((n,k,t,r,hits,cases,str(p.rewards[t][r])))
            for s,hits in enumerate(runs[k]):
                assert Fraction(hits,total)==p.records[s],(n,k,s)
                thresholds.append((n,k,s,hits,total))
            neither,only_base,only_dp,both = paired[k]
            best = Fraction(max(runs[k]),total)
            assert Fraction(only_dp+both,total)==p.optimal, (n,k)
            assert Fraction(only_base+both,total)==best, (n,k)
            gap = p.optimal-best
            if k==1 or k==n:
                assert gap==0 and (k!=n or best==1)
            if k==2:
                assert (gap>0)==(n>=5)
            if (n,k)==(3,1):
                assert best==Fraction(1,2)
            results.append((n,k,total,p.optimal,best,gap,'|'.join(map(str,p.skips)),neither,only_base,only_dp,both))
        print(f'N={n}: {total} permutations; {n} targets verified')
    write(out,'states.csv','n k t r hits cases probability',states)
    write(out,'thresholds.csv','n k skipped hits permutations',thresholds)
    write(out,'paired.csv','n k permutations optimal record gap best_skips neither record_only optimal_only both',results)
    print(f'{len(results)} model pairs, {len(states)} conditional cells, {len(thresholds)} record thresholds; exact agreement')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    audit(parser.parse_args().out)

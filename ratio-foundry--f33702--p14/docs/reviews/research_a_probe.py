"""Exhaustively verify published 16-wheel workshop using combinations of distinct parts."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import prod
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
fixture = root/'examples/workshop-deep.json'
job = json.loads(fixture.read_text()); assert set(job['stock'].values()) == {1}
stock = tuple(sorted(map(int, job['stock'])))
target = Fraction(job['target']); tolerance = Fraction(job['tolerance'])
report = json.loads(subprocess.check_output([sys.executable,'-B',str(root/'ratio_foundry.py'),str(fixture),'--format','json'],text=True))
first = None; prior = None
for s,row in enumerate(report['by_stage'],1):
    number = 0; best_num=best_den=None; winners=Counter(); winning_pairs=set()
    for a in combinations(stock,s):
        den=prod(a)*target.numerator; others=tuple(v for v in stock if v not in a)
        for b in combinations(others,s):
            number+=1; num=abs(prod(b)*target.denominator-den)
            compare = -1 if best_den is None else num*best_den-best_num*den
            if compare<0:
                best_num,best_den=num,den; winners.clear(); winning_pairs.clear()
            if compare<=0:
                winners[str(Fraction(prod(b),prod(a)))]+=1; winning_pairs.add((a,b))
    error = Fraction(best_num,best_den)
    assert (number,error,dict(winners))==(row['allocations'],Fraction(row['relative_error']),row['best_ratios'])
    assert row['pareto'] == (prior is None or error<prior)
    if prior is None or error<prior: prior=error
    if first is None and error <= tolerance: first=s
    for w in row['witnesses']:
        a,b=map(tuple,zip(*w['pairs'])); assert (tuple(sorted(a)),tuple(sorted(b))) in winning_pairs
    print(s,number,error,dict(winners))
assert first==report['first_acceptable_stages']==5

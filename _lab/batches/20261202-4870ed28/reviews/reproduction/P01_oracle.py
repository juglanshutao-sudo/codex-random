"""Individual labelled-toss oracle, plus a numerical boundary probe."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from stopcount import analyze

cases = terminal_checks = 0
for cap in range(1, 8):
    for r in range(1, cap+1):
        for prob in (F(0), F(1,20), F(1,4), F(1,2), F(3,4), F(19,20), F(1)):
            masses, firsts = Counter(), Counter()
            for seq in product((0,1), repeat=cap):
                k = 0
                for t, value in enumerate(seq, 1):
                    k += value
                    if k == r:
                        break
                state = (t,k,'hit' if k == r else 'cap')
                weight = prob**sum(seq)*(1-prob)**(cap-sum(seq))
                masses[state] += weight
                firsts[state] += weight * seq[0]
            for confidence in (F(1,2), F(4,5), F(19,20)):
                rows, results = analyze('capped',r,float(prob),cap,confidence=float(confidence))
                expected_coverage = 0
                for row in rows:
                    t,k,reason = (row[n] for n in ('t','k','reason'))
                    mass = masses[t,k,reason]
                    assert abs(float(mass)-row['mass']) < 2e-14
                    if mass:
                        assert abs(float(firsts[t,k,reason]/mass)-row['conditional']) < 2e-14
                    statistic = F(k,t)
                    tails = [sum(w for (j,l,_),w in masses.items() if (F(l,j)-statistic)*sign >= 0)
                             for sign in (-1,1)]
                    included = min(tails) >= (1-confidence)/2
                    assert included == bool(row['stop_covers']), (cap,r,prob,row)
                    expected_coverage += mass*included
                    terminal_checks += 1
                assert abs(float(expected_coverage)-results['cover_stop']) < 2e-14
                assert expected_coverage >= confidence
                cases += 1
print(f'Labelled Bernoulli sequences: {cases} capped scenarios; {terminal_checks} per-state exact mass/tail checks.')
rows, metrics = analyze('inverse',1,.5,limit=1)
assert metrics['mass'] == metrics['tail_mass'] == .5
assert metrics['bias_proportion'] <= math.log(2)-.5 <= metrics['bias_proportion']+metrics['tail_mass']
print('Short cutoff r=L=1,p=.5: mass=.5 tail=.5; exact geometric bias log(2)-.5 inside published bracket.')

# A double-precision subnormal p permits finite endpoints, but the analytic mean overflows.
args = ['run.py','case','inverse','--r','1','--limit','1','--p','1e-309']
proc = subprocess.run([sys.executable,'-B',*args], capture_output=True, text=True)
print(f'Boundary command: python3 -B {" ".join(args)}\nexit={proc.returncode}, response={proc.stderr.strip() or proc.stdout.strip()}')
# Directly check a state assigned a positive probability representable by binary64.
from math import comb
rows, metrics = analyze('fixed',1,.01,cap=300)
row = rows[170]
oracle = float(F(comb(300,170)*99**130,100**300))
print(f'Fixed C=300,p=.01,k=170: state mass={row["mass"]!r}, exact rational rounded to float={oracle:.17g}.')
print('Fixed CSV/README scope: this is an allowed individual state outside the preregistered grid.')

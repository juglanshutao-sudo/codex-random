"""Compare the new quota sweep to fresh labelled permutations."""
from itertools import permutations, product
from fractions import Fraction
from math import factorial
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from power import QuotaProfile

checked = 0
for w in product(range(3),repeat=4):
    if not sum(w):
        continue
    profile = QuotaProfile(w)
    for q in range(1,sum(w)+1):
        win, joint = [0]*4, [0]*4
        for perm in permutations(range(4)):
            def pivot(seq):
                before=0
                for i in seq:
                    before+=w[i]
                    if before>=q:
                        return i
            a, b = pivot(perm), pivot(reversed(perm))
            win[a]+=1
            joint[a]+=int(a==b)
        truth = profile.at(q)
        assert truth.power == tuple(Fraction(x,factorial(4)) for x in win)
        assert truth.both == tuple(Fraction(x,factorial(4)) for x in joint)
        assert truth == profile.at(sum(w)-q+1)
        checked+=1
print(checked,"four-voter thresholds match independent permutations including powers, joint probabilities, dual quotas")

"""Closed form for a scaled, maximal-size symmetric voting game with dummies."""
from fractions import Fraction
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from power import QuotaProfile
active, unit = 121, 10**40
profile = QuotaProfile([unit]*active+[0]*7)
p = (Fraction(1,active),)*active + (0,)*7
for k in range(1,active+1):
    for q in ((k-1)*unit+1,k*unit):
        truth = profile.at(q)
        assert truth.power == p
        assert truth.both == (p if k==61 else (0,)*128)
        iid, paired = truth.risks(128)
        assert paired/iid == (2 if k==61 else Fraction(119,120))
print('128 voters, 121 equal active and 7 dummies; 242 quota endpoints, 10^40 scale; exact risks and overlaps agree')

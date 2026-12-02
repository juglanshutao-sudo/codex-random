from fractions import Fraction as F
from math import floor
from random import Random
from tickcarry import Phase, Packet, trace
rng = Random(10204)
checks=ties=0
rounding=lambda x: floor(x+F(1,2))
for trial in range(48):
 rate=rng.choice([1, 24000, 48000])
 plans=[];expected=[];base=0
 for clip in range(8):
  source=F(rng.randint(0,6),rng.choice([2,3,5,11])) # sample units
  elapsed=F(0)
  for i in range(3):
   fps=rng.choice([F(2),F(24000,1001),F(31,3),F(96000)])
   n=rng.randint(1,3)
   plans.append(Packet('same',n,fps,source/rate if i==0 else None))
   for _ in range(n):
    elapsed+=rate/fps;ideal=source+elapsed
    expected.append(base+rounding(ideal)-rounding(source));ties+=int(ideal%1==F(1,2))
  base=expected[-1]
 rows=list(trace(plans,rate,'clip_reset','independent'))
 assert [row['end'] for row in rows]==[row['oracle'] for row in rows]==expected
 checks+=len(rows)
p=Phase()
for n in (3,5,7,11,13,17,19,23,29,31,37,41,43):
 p.set_rate(F(1,n))
 assert p.denominator<=2*n
 for _ in range(n):p.advance()
p.set_rate(F(1))
assert (p.numerator,p.denominator)==(1,2)
print('Random(10204):',checks,'trimmed frame endpoints agree with direct Q(s+d)-Q(s),',ties,'ties, 48 plans. Final aligned prime-grid phase',p.numerator,p.denominator)

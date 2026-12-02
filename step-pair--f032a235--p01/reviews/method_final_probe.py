"""Run in a frozen Step Pair project; compare physical propagation in 192 directions."""
import math
from fractions import Fraction as F
from pathlib import Path
import sys
import mpmath as mp
sys.path.insert(0, str(Path.cwd()))
from gain import EnergyEnvelope
mp.mp.dps=75

def step(s):
    u = mp.mpf(s.numerator) / s.denominator
    kick=mp.matrix([[1,0],[-u/2,1]])
    drift=mp.matrix([[1,u],[0,1]])
    return kick*drift*kick

worst=0
for u,w,n in [(F(23,17),F(13,10),997),(F(9,5),F(19,20),129),(F(8,5),F(9,10)+F(1,10**15),997),
              (F(8,5),F(9,10)-F(1,10**15),997),(F(8,5),F(9,10),997),(F(9,5),F(9,5),129)]:
    powers=(step(w)*step(u))**n
    vals=[mp.log(mp.norm(powers*mp.matrix([mp.cos(mp.pi*j/192),mp.sin(mp.pi*j/192)]))**2)
          for j in range(192)]
    claim=EnergyEnvelope.from_steps(u,w).log_gain(n)
    gram=powers.T*powers
    eig=mp.eigsy(gram,eigvals_only=True)
    ref=mp.log(eig[-1,0] if eig.rows==1 else eig[1])
    err=float(abs(ref-claim))
    diff=float(ref-max(vals))
    # A direction at angular distance at most pi/(2*192) from the maximizer
    # attains at least cos(distance)^2 times the maximal energy gain.
    assert err<1e-10 and -1e-50<diff<=-2*math.log(math.cos(math.pi/384))+1e-12
    print(u,w,n,'log gain',round(claim,10),'abs error',f'{err:.3g}','angular-grid shortfall',f'{diff:.5g}')
    worst=max(worst,err)
print('maximum absolute error',worst)

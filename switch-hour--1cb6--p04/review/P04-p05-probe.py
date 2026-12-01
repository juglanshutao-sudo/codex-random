from pathlib import Path
import sys
from decimal import Decimal as D, getcontext
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from thermostat import Config, simulate, oracle
getcontext().prec=55
a = D(14400)*(D(15)/13).ln(); b=D(14400)*(D(13)/11).ln()
cfg = Config()
for k in (0,1,10,18):
    exact = D(k)*(a+b)+a
    for delta in (D('-0.000001'), D('0.000000005'), D('0.000001')):
        H = float(exact+delta)
        expected = 2*k + int(D.from_float(H)>=exact)
        counts = [len(simulate(cfg,H,h,'split').events) for h in (15,300,7200)]
        ref = len(oracle(cfg,H).events)
        print(k+1, 'warm-end', float(delta), repr(H), 'expected',expected,'oracle',ref,'split',counts)
H=D(86400)
full=int(H//(a+b))
on=D(full)*a+min(H-D(full)*(a+b),a)
print('independent 24h power', D('2.6')*on/3600)

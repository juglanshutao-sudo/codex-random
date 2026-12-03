"""Independent target-switch control; isolated local offsets on a clean AR(1)."""
import math
import statistics
import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from core import estimate, profile

n, a, rho = 256, 15, .8
stats = {name: [[], []] for name in ('latent','observed')}
for r in range(200):
    y=profile(n,rho,71302+r)
    y[n//2]+=a
    score={k:[[],[]] for k in stats}
    for h in range(1,13):
        est=estimate(y,h)
        # Spatial average over i of E[(X[i+h]-X[i])**2]/2 for X=stationary field + fixed spike.
        # Exactly two contaminated cross-boundary pairs exist for this position and all tested lags.
        targets={'latent':1-rho**h,'observed':1-rho**h+a*a/(n-h)}
        for target,value in targets.items():
            for j in range(2):
                score[target][j].append(abs(est[j]-value))
    for key in stats:
        for j in range(2):
            stats[key][j].append(statistics.fmean(score[key][j]))
for key, (m,ch) in stats.items():
    m,ch=map(statistics.median,(m,ch))
    print(key,'M',round(m,8),'CH',round(ch,8),'R',round(1-ch/m,8))

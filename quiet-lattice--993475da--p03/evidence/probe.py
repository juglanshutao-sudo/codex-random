import numpy as np
u,v=np.random.default_rng(33).uniform(-.5,.5,(2,8192))
for x in (0.,.5):
    for label,d,undo in [('tpdf',u+v,0.),('sub',u,u)]:
        e=np.floor(x+d+.5)-undo-x
        print(f'{x:.2f} {label} mean={e.mean():.5f} var={e.var():.5f} P(|e|<.25)={np.mean(abs(e)<.25):.5f}')

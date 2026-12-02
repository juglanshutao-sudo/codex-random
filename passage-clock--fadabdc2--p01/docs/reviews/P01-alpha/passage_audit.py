import csv, json, sys
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D, localcontext
from random import Random
def rows(p): return list(csv.DictReader(open(p)))
def dec(fr): return D(fr.numerator)/D(fr.denominator)
root=Path(sys.argv[1]); config=json.loads((root/'study.json').read_text())
states={(r['case'],int(r['state'])):r for r in rows(root/'evidence/states.csv')}
summary={r['case']:r for r in rows(root/'evidence/summary.csv')}
batch=rows(root/'evidence/batches.csv')
rng=Random(849103)
with localcontext() as ctx:
    ctx.prec=55
    for case in config['cases']:
        name=case['name']; M=case['width']; initial=case['start']; s=F(case['hold'])
        law=case['up'] if isinstance(case['up'],list) else [case['up']]*(M-1)
        p=[F(0)]+[F(x) for x in law]+[F(0)]
        # Forward transient mass, tabulating exit probabilities and first moments.
        v=[D(0)]*(M+1); v[initial]=1; U=T=J=D(0)
        ph=[dec((1-s)*x) for x in p]; qh=[dec((1-s)*(1-x)) for x in p]; sh=dec(s)
        for tick in range(1,10000):
            high=v[M-1]*ph[M-1]; low=v[1]*qh[1]; U+=high; T+=tick*(low+high); J+=tick*high
            v=[D(0)]+[v[i-1]*ph[i-1]+v[i]*sh+v[i+1]*qh[i+1] for i in range(1,M)]+[D(0)]
            if sum(v)<D('1e-38'): break
        row=states[name,initial]
        err=max(abs(calc/dec(F(row[key]))-1) for calc,key in [(U,'u_fraction'),(T,'t_fraction'),(J/U,'upper_t_fraction')])
        assert err<D('1e-27')
        selected=[r for r in batch if r['case']==name]
        hits=sum(int(r['hits']) for r in selected); zeros=sum(int(r['hits'])==0 for r in selected)
        assert (hits,zeros)==(int(summary[name]['hits']),int(summary[name]['zero_batches']))
        # Fresh integer-only path simulation (separate draw for holding).
        new_hits=steps=win_steps=0
        for _ in range(4096):
            i=initial; k=0
            while 0<i<M:
                k+=1
                if s and rng.randrange(s.denominator)<s.numerator: continue
                cur=p[i]; i+=1 if rng.randrange(cur.denominator)<cur.numerator else -1
            steps+=k
            if i==M: new_hits+=1; win_steps+=k
        print(f'{name:15} series_steps={tick:4} max_rel={err:.2E} saved_hits/zeros={hits}/{zeros} fresh_hits={new_hits} fresh_mean_t={steps/4096:.4f} fresh_conditional={win_steps/new_hits if new_hits else None}')

import csv,gzip,math,sys
from collections import Counter
from pathlib import Path
base=Path(sys.argv[1])
case=Path(sys.argv[2])
for path in [base/"evidence/study",case]:
    rows=list(csv.DictReader(gzip.open(path/"curves.csv.gz","rt")))
    summary=list(csv.DictReader((path/"summary.csv").open()))
    hm=max(abs(float(r['magnetization'])-((1 if r['initial']=='plus' else 0 if r['initial']=='alternating' else 0.2)*(1-(1-math.tanh(2*float(r['beta_j'])))/int(r['length']))**int(r['step']))) for r in rows if r['kernel']=='heatbath')
    ee=max(abs(float(r['eq_energy'])+((lambda u,n:(u+u**(n-1))/(1+u**n))(math.tanh(float(r['beta_j'])),int(r['length'])))) for r in summary)
    by={}
    for r in rows:
        k=tuple(r[n] for n in ('length','beta_j','initial','kernel'))
        last=by.setdefault(k,[-1]*3)
        for i,n in enumerate(['energy_bias','magnetization_bias','tv']):
            if float(r[n])>0.05: last[i]=int(r['step'])
    for r in summary:
        k=tuple(r[n] for n in ('length','beta_j','initial','kernel'))
        want=['' if i==int(r['horizon']) else str(i+1) for i in by[k]]
        assert want==[r[n] for n in ['energy_t','magnetization_t','tv_t']]
    print(len(rows),'curve rows,',len(summary),'summary rows; max heat-bath analytic error',hm,'equilibrium energy error',ee)
    main=[r for r in summary if r['initial']=='plus' and float(r['beta_j']) in (0.7,1.0)]
    if main:
        print('H1 energy-first',sum(r['order']=='energy_first' for r in main),'of',len(main),'mag censored',sum(r['magnetization_t']=='' for r in main))

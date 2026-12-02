import csv, gzip, json, math, pathlib, subprocess, sys
from fractions import Fraction as F
src,d=map(pathlib.Path,sys.argv[1:])
data={'lengths':[3,5,8],'initials':['alternating','minus'],'steps':16,'beta_j':[0],'epsilon':.5}
total=0
for tag,eps in [('below',math.nextafter(.5,0)),('equal',.5),('above',math.nextafter(.5,1))]:
    data['epsilon']=eps;config=d/(tag+'.json');config.write_text(json.dumps(data));out=d/tag
    subprocess.run([sys.executable,'-B',str(src/'spin_window.py'),'--study',str(config),'--out',str(out)],check=True,stdout=subprocess.DEVNULL)
    with gzip.open(out/'curves.csv.gz','rt') as f: rows=list(csv.DictReader(f))
    vals={}
    for n in data['lengths']:
        size=2**n
        for init in data['initials']:
            state=0 if init=='minus' else int(('10'*n)[:n],2)
            for kern in ('metropolis','heatbath'):
                stay=0 if kern=='metropolis' else n
                counts=[int(v==state) for v in range(size)];den=1
                for t in range(17):
                    mags=[2*v.bit_count()-n for v in range(size)]
                    Es=[2*(v^(((v<<1)&(size-1))|(v>>(n-1)))).bit_count()-n for v in range(size)]
                    direct=[abs(F(sum(c*w for c,w in zip(counts,Es)),den*n)),abs(F(sum(c*w for c,w in zip(counts,mags)),den*n)),
                            sum(abs(F(c,den)-F(1,size)) for c in counts)/2]
                    vals[n,init,kern,t]=['out' if x>F(eps) else 'in' for x in direct]
                    counts=[stay*counts[v]+sum(counts[v^(1<<j)] for j in range(n)) for v in range(size)]
                    den*=n+stay
    for r in rows:
        assert vals[int(r['length']),r['initial'],r['kernel'],int(r['step'])]==[r[k] for k in ('energy_band','magnetization_band','tv_band')]
        total+=3
print('independent exact full-state labels',total)

import csv, json, math, statistics, subprocess, tempfile
from pathlib import Path
c = json.loads(Path("examples/registered.json").read_text())
radii=[d/2 for d in c['diameters']]
F=c['frame']
summ=list(csv.DictReader(Path("reproduction/summary.csv").open()))
for row in summ:
    if row['method']!='slab_touch': continue
    t=float(row['width'])
    vol=lambda r:F**2*t+2*(F**2+2*F*t)*r+math.pi*(2*F+t)*r**2+4*math.pi*r**3/3
    predicted=sum(p*vol(r) for p,r in zip(c['probabilities'],radii))/(F**2*t)
    ratio=float(row['mean_ratio'])
    stderr=float(row['se_density'])/float(row['truth_density'])
    print(f't={t:g} touch predicted={predicted:.6f} observed={ratio:.6f} z={(ratio-predicted)/stderr:.3f}')
c.update(first_seed=-2,replicates=5)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); (p/'case.json').write_text(json.dumps(c))
    run=subprocess.run(['python3','-B','section_census.py','run',str(p/'case.json'),'--out',str(p/'case')],capture_output=True,text=True)
    print('signed-seed return',run.returncode,run.stderr.strip())
    if (p/'case/raw.csv').exists():
        rows=list(csv.DictReader((p/'case/raw.csv').open()))
        for seed in (-2,-1,0,1,2):
            rec=[int(row['count']) for row in rows if int(row['seed'])==seed]
            print('seed',seed,rec)

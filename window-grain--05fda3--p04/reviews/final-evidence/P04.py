from pathlib import Path
import csv,subprocess,sys,tempfile
import numpy as np

project=Path(sys.argv[1]); pts=[(.02,.02),(.98,.98),(.02,.98),(.51,.48),(.70,.13)]
def integrate(r,n):
    # Integrate via periodic individual point membership, independent of pair overlaps.
    t=(np.arange(n)+.5)/n; acc=np.zeros((n,n),dtype=np.int16)
    for x,y in pts:
        dx=np.abs((t-x+.5)%1-.5);dy=np.abs((t-y+.5)%1-.5)
        acc+=dx[:,None]**2+dy[None,:]**2<=r*r
    return acc.var()
with tempfile.TemporaryDirectory() as f:
    p=Path(f)/'spots.csv';p.write_text('x,y\n'+''.join(f'{x},{y}\n' for x,y in pts)); radii=[.15,.25,.45,.5]
    got=subprocess.check_output([sys.executable,'-B',str(project/'window_grain.py'),'inspect',str(p),'--radii',*map(str,radii),'--windows','100'],text=True)
    for row in csv.DictReader(got.splitlines()):
        r=float(row['radius']);exact=float(row['exact_torus_variance']); a,b=integrate(r,801),integrate(r,1401)
        print(r,'analytical',exact,'midpoint 801 / 1401',a,b,'fine difference',abs(b-exact))
        assert abs(b-exact)<.001

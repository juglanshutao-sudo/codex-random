"""Run from the project root with the independent sweep directory as argument."""
import csv,json,sys,subprocess,tempfile
from pathlib import Path
from math import pi
import numpy as np
from scipy.optimize import brentq
base=Path(sys.argv[1])
with (base/'raw.csv').open() as f: rows=list(csv.DictReader(f))
ref=[r for r in rows if r['method']=='series' and r['short_intervals']=='64']
fine=[r for r in rows if r['method']=='finite_difference' and r['short_intervals']=='64']
def independent(a,b,upper=1401):
    odd=np.arange(1.,upper,2)
    i,j=odd[:,None],odd[None,:]
    return float(256*a*b/pi**6*np.sum(1/(i*i*j*j*((i/a)**2+(j/b)**2))))
print('raw',len(rows),'ratio count',len(ref),'max absolute finite difference rel error',max(abs(float(r['J_relative_error'])) for r in fine))
for r in ref:
    a=10*float(r['aspect_ratio']);b=10.
    independent_j=independent(a,b)
    print('series',a/b,'project',r['J_mm4'],'double-sine',independent_j,'relative',float(r['J_mm4'])/independent_j-1)
print('5% reference-J error',brentq(lambda a:(a/3)/independent(a,1)-1.05,12.,16.))
print('5% reference-twist error',brentq(lambda a:independent(a,1)/(a/3)-.95,12.,16.))
for ratio,b,torque in [(1.37,4.3,-7.),(12.8,10.,1.),(12.8,10.,0.),(31.125,.12,2.4)]:
    case={'side_x_mm':b,'side_y_mm':ratio*b,'intervals_short':39,'length_mm':444,'shear_gpa':27,'torque_nm':torque}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); p=root/'input.json';p.write_text(json.dumps(case));out=root/'run'
        subprocess.run([sys.executable,'cli.py','solve',str(p),'--out',str(out)],check=True,stdout=subprocess.DEVNULL)
        raw=json.loads((out/'solution.json').read_text())
        fd=raw['methods']['finite_difference']; strip=raw['methods']['thin_strip']
        f=list(csv.DictReader((out/'field.csv').open()))
        area=case['side_x_mm']*case['side_y_mm']/raw['nx_intervals']/raw['ny_intervals']
        print('offgrid',ratio,b,torque,'J from field',sum(float(k['prandtl_phi_mm2']) for k in f)*2*area,'exported J',fd['J_mm4'],'strip relative J/twist',strip['J_relative_error'],strip['twist_relative_error'])

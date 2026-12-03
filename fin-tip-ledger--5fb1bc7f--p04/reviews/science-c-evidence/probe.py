"""Run from project root. Accept the independent sweep directory."""
import csv,json,math,sys,tempfile,subprocess
from pathlib import Path
from collections import Counter
s=Path(sys.argv[1])
with (s/'models.csv').open() as f: models=list(csv.DictReader(f))
with (s/'grids.csv').open() as f: grids=list(csv.DictReader(f))
violations=Counter((row['tip_to_side_h'],method) for row in models for method in ('adiabatic','corrected') if abs(float(row['err_'+method]))>.01)
print('counts',len(models),len(grids),sorted(violations.items()))
orders=[float(r['order_previous']) for r in grids if r['order_previous']]
print('orders',min(orders),max(orders),'max closure',max(abs(float(r['balance_abs_fraction'])) for r in grids))
# Independent form for the Robin conductance: solve two linear equations for exp(±mx) coefficients.
import numpy as np
ref_error=[]
for r in models:
    d=.004;area=math.pi*d*d/4;axial=20*area
    m=math.sqrt(float(r['h_side_W_m2K'])*math.pi*d/axial)
    L=float(r['length_m']); tip=float(r['h_tip_W_m2K'])*area
    dl=math.exp(m*L);dr=1/dl
    coeff=np.linalg.solve([[1,1],[(axial*m+tip)*dl,(tip-axial*m)*dr]],[70,0])
    q=axial*m*(coeff[1]-coeff[0])
    ref_error.append(abs(q-float(r['q_robin_W'])))
print('max difference against 2x2 boundary-value system W',max(ref_error))
for M,bi,r in [(.3,.035,0),(.3,.035,.5),(.3,.035,.9),(.3,.035,math.tanh(math.sqrt(.035))/math.sqrt(.035)),(.3,.035,1.3),(1.3,.035,1.3)]:
    dim=.004; k=20;h=4*k*bi/dim
    c=dict(shape='circular',diameter_m=dim,length_m=M/math.sqrt(4*h/(k*dim)),k_W_mK=k,h_side_W_m2K=h,h_tip_W_m2K=h*r,T_base_K=295,T_air_K=325,cells=43)
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'c.json'; f.write_text(json.dumps(c));out=Path(td)/'o'
        subprocess.run([sys.executable,'ledger.py','solve',str(f),'--out',str(out)],check=True,stdout=subprocess.DEVNULL)
        raw=json.loads((out/'summary.json').read_text())
        print('mL,Bi,ratio',M,bi,r,'Robin W',raw['q_robin_W'],'corrected-error',raw['err_corrected'],'adiabatic-error',raw['err_adiabatic'],'FVM-error',raw['err_fvm'])

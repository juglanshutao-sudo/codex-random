"""Check band intervals using independent dimensional heat rate from a two-equation boundary system."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,json,math,subprocess,sys
import numpy as np
from scipy.optimize import brentq
c=json.loads(Path('examples/cold.json').read_text())
def g(q,ratio):
    A=math.pi*c['diameter_m']**2/4; P=math.pi*c['diameter_m']; k=c['k_W_mK'];h=c['h_side_W_m2K']
    m=math.sqrt(h*P/k/A); delta=c['T_base_K']-c['T_air_K'];x=c['length_m']+(A/P if q=='corrected' else 0); z=ratio*h*A if q=='ref' else 0
    a=math.exp(m*x); b=1/a
    x1,x2=np.linalg.solve([[1,1],[(k*A*m+z)*a,(z-k*A*m)*b]],[delta,0])
    return k*A*m*(x2-x1)
for tol in (0,.01,.12,1.5):
    with TemporaryDirectory() as d:
        dest=Path(d)/'out'
        subprocess.run([sys.executable,'ledger.py','band','examples/cold.json','--out',str(dest),'--tolerance',str(tol)],check=True,stdout=subprocess.DEVNULL)
        data=json.loads((dest/'bands.json').read_text())
        subprocess.run([sys.executable,'ledger.py','replay',str(dest)],check=True,stdout=subprocess.DEVNULL)
        rho=data['rho_equal_accuracy'];Q=g('ref',rho)
        assert abs(abs(g('corrected',0)-Q)-abs(g('adiabatic',0)-Q)) < 1e-13
        for method,interval in data['intervals'].items():
            lo,hi=interval['lower'],interval['upper']
            def error(r):return abs(g(method,0)/g('ref',r)-1)
            for x in np.geomspace(.0001,500,301):
                assert ((x>=lo and (hi is None or x<=hi)) == (error(x)<=tol)),(x,tol,method)
            if lo>0 or tol==0: assert abs(error(lo)-tol)<3e-13
            if hi is not None: assert abs(error(hi)-tol)<3e-13
            print('tolerance',tol,'method',method,'lo',lo,'hi',hi,'input',interval['input_within'],'equal accuracy',rho)

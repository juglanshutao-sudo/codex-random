"""Check closed tolerance intervals against dimensionless closed forms derived from physical heat flux."""
import json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
def cli(*args):
    p=subprocess.run([sys.executable,'ledger.py',*map(str,args)],capture_output=True,text=True,check=True)
    print('$ python ledger.py',*args,p.stdout.strip())
with tempfile.TemporaryDirectory() as td:
    d=Path(td);f=d/'in.json'
    for n,(bi,M,tol) in enumerate([(.05,.2,0),(.05,.2,.01),(.014,.66,.003),(.09,3,.01),(.09,4.2,1.),(.05,.17,3.)]):
        c=json.loads(Path('examples/cold.json').read_text())
        diam=c['diameter_m'];k=c['k_W_mK'];h=4*k*bi/diam;m=math.sqrt(4*h/(k*diam))
        c.update(length_m=M/m,h_side_W_m2K=h,h_tip_W_m2K=.7*h)
        f.write_text(json.dumps(c))
        cli('band',f,'--tolerance',tol,'--out',d/str(n))
        cli('replay',d/str(n))
        b=json.loads((d/str(n)/'bands.json').read_text())
        s=math.sqrt(bi)
        def q(r):
            return (math.sinh(M)+r*s*math.cosh(M))/(math.cosh(M)+r*s*math.sinh(M))
        target={'corrected':math.tanh(M+s),'adiabatic':math.tanh(M)}
        tie=b['rho_equal_accuracy']; matched=b['rho_equal_flux']
        def error_gap(r):
            return abs(target['adiabatic']/q(r)-1)-abs(target['corrected']/q(r)-1)
        assert abs(error_gap(tie))<3e-14 and error_gap(.999*tie)<0<error_gap(1.001*tie)
        assert abs(target['corrected']/q(matched)-1)<3e-14
        print('equal accuracy, zero bias, direct heat-flow gaps',tie,matched,error_gap(tie),target['corrected']/q(matched)-1)
        for k,row in b['intervals'].items():
            lo,hi=row['lower'],row['upper']
            if tol==0:
                assert lo==hi and abs(target[k]/q(lo)-1)<4e-15
            else:
                for r in np.r_[0., np.geomspace(1e-6,1e6,301)]:
                    assert ((lo<=r and (hi is None or r<=hi)) == (abs(target[k]/q(r)-1)<=tol))
                for x in [lo,hi]:
                    if x not in (None,0):assert abs(abs(target[k]/q(x)-1)-tol)<3e-14
            print('Bi, M, tolerance, method, low, high',bi,M,tol,k,lo,hi)

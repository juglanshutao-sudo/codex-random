"""Use a general purpose collocation BVP solver as a separately implemented reference."""
import csv,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
from scipy.integrate import solve_bvp
def run(*args):
    r=subprocess.run([sys.executable,*map(str,args)],check=True,text=True,capture_output=True)
    print('$ python',*args,r.stdout.strip(),r.stderr.strip())
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    run('test_ledger.py')
    run('ledger.py','sweep','--out',out/'sweep')
    run('ledger.py','replay',out/'sweep')
    rows=list(csv.DictReader((out/'sweep/models.csv').open()))
    # Dimensionless derivative y' is with respect to t=x/L. q=-kA*delta*y'(0)/L.
    errors=[]
    for r in rows:
        M=float(r['mL']);bi=float(r['Bi_side']);ratio=float(r['tip_to_side_h'])
        k=20;diam=.004;theta=70;L=float(r['length_m']);A=math.pi*diam**2/4
        x=np.linspace(0,1,16)
        sol=solve_bvp(lambda t,y:np.vstack((y[1],M**2*y[0])),
            lambda left,right:np.array([left[0]-1,right[1]+M*ratio*math.sqrt(bi)*right[0]]),
            x,np.array([np.ones_like(x),np.zeros_like(x)]),tol=1e-9,max_nodes=10000)
        assert sol.success
        q=-(k*A*theta/L)*sol.y[1,0]
        errors.append(abs(q/float(r['q_robin_W'])-1))
    print('independent_BVP_conditions, max_rel_delta',len(errors),max(errors))
    base=json.loads(Path('examples/pin.json').read_text());k=20;diam=.004;bi=.05
    h=4*k*bi/diam;m=math.sqrt(4*h/(k*diam));rstar=math.tanh(math.sqrt(bi))/math.sqrt(bi)
    for ix,(M,r) in enumerate([(M,r) for M in (.2,1.,2.) for r in (.95,rstar,1.)]):
        c={**base,'length_m':M/m,'h_side_W_m2K':h,'h_tip_W_m2K':h*r}
        f=out/'in.json'; f.write_text(json.dumps(c));dest=out/str(ix)
        run('ledger.py','solve',f,'--out',dest)
        s=json.loads((dest/'summary.json').read_text())
        print('M, tip/side, corrected_relative_error:',M,r,s['err_corrected'])

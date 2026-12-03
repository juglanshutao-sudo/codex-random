"""Independent validation. Use Gemmi central differences and NumPy eigenspectra."""
import json
import math
from pathlib import Path
import subprocess
import sys

import gemmi
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
AXES=['a','b','c','alpha','beta','gamma']
cases=[('published','compound_2.cif',None),('training_typo','transcription.cif',None),
       ('restricted_background','coupled.cif','coupled.json')]


def spectrum_interval(matrix, i, j):
    # Search the two PSD boundaries numerically from the known feasible baseline.
    mid=matrix[i,j]
    def valid(r):
        copy=matrix.copy()
        copy[i,j]=copy[j,i]=r
        return np.linalg.eigvalsh(copy)[0] >= -1e-13
    ends=[]
    for limit in (-1.,1.):
        good,bad=mid,limit
        if valid(limit):
            ends.append(limit)
            continue
        for _ in range(56):
            test=(good+bad)/2
            if valid(test):
                good=test
            else:
                bad=test
        ends.append(float(good))
    return ends


def run_case(label, filename, model):
    path=ROOT/'examples'/filename
    cmd=[sys.executable,'-B',str(ROOT/'desk.py'),'review',str(path),'--json','--vary','a','b']
    if model:
        cmd.extend(['--block','cube','--model',str(ROOT/'examples'/model)])
    r=json.loads(subprocess.check_output(cmd))['blocks'][0]
    s=r['pair_sensitivity']
    ref_block=gemmi.cif.read_file(str(path)).sole_block()
    tags=['_cell_length_'+k for k in AXES[:3]]+['_cell_angle_'+k for k in AXES[3:]]
    x=np.array([gemmi.cif.as_number(ref_block.find_value(tag)) for tag in tags])
    # Read independently scaled s.u. values from each published/test case.
    sigma=[.0004,.0006,.0004,.004,.003,.004] if not model else [.02,.02,.02,0,0,0]
    gradient=[]
    for i in range(6):
        step=1e-5
        h=np.zeros(6)
        h[i]=step
        gradient.append((gemmi.UnitCell(*(x+h)).volume-gemmi.UnitCell(*(x-h)).volume)/(2*step))
    # Independent construction of the background matrix from fixture assumptions.
    if model:
        R=np.array([[1,.64,.8],[.64,1,.8],[.8,.8,1]])
    else:
        R=np.eye(6)
    weights=(np.array(gradient)*sigma)[:len(R)]
    lo,hi=spectrum_interval(R,0,1)
    bounds=[]
    for edge in [lo,hi]:
        M=R.copy()
        M[0,1]=M[1,0]=edge
        bounds.append(math.sqrt(max(0,float(weights@M@weights))))
    bounds.sort()
    rho_error=max(abs(a-b) for a,b in zip([lo,hi],s['rho_interval']))
    su_error=max(abs(a-b) for a,b in zip(bounds,s['su_interval_A3']))
    assert rho_error < 1e-10 and su_error < 1e-7
    return dict(case=label,gemmi_central_weights_A3=weights.tolist(),eigen_rho=[lo,hi],
                oracle_su_A3=bounds,product_su_A3=s['su_interval_A3'],
                max_abs_rho_error=rho_error,max_abs_su_error_A3=su_error,
                required_rho=s['required_rho'],reported_feasible=s['declared_within'])


if __name__=='__main__':
    print(json.dumps(dict(gemmi=gemmi.__version__,numpy=np.__version__,
                         cases=[run_case(*case) for case in cases]),indent=2))

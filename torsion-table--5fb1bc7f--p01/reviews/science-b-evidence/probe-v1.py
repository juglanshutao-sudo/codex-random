"""Run from an extracted P01 project. All generated files stay in a temporary folder."""
import json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

def run(*args):
    p=subprocess.run([sys.executable,*map(str,args)],check=True,text=True,capture_output=True)
    print("$ python",*args,p.stdout.strip(),p.stderr.strip(),sep=" ")

# Independent double sine expansion on [0,a] x [0,1].
# J = 256*a/pi^6 sum 1/(i²j²(i²/a²+j²)), i,j positive odd.
# Omitting i>K costs at most 256*a/pi^6 * a²/(3K³)*pi²/8, similarly for j.
def sine_sum(a,K=999):
    k = np.arange(1,K+1,2,dtype=float)
    i,j = k[:,None],k[None,:]
    s = 256*a/math.pi**6
    return s*np.sum(1/(i**2*j**2*(i**2/a**2+j**2))),s*math.pi**2*(a*a+1)/(24*K**3)

with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    run('verify.py')
    run('cli.py','sweep','--out',out/'sweep')
    print('sweep:',(out/'sweep/summary.json').read_text())
    for ratio in (1.,2.375,12.8):
        # Negative applied torque and nonintegral aspect ratio.
        c=dict(side_x_mm=ratio,side_y_mm=1,intervals_short=24,length_mm=234,shear_gpa=7.9,torque_nm=-.4)
        f=out/'input.json';f.write_text(json.dumps(c))
        run('cli.py','solve',f,'--out',out/'run')
        d=json.loads((out/'run/solution.json').read_text())
        m=d['methods']
        J,bound=sine_sum(ratio)
        diff=m['series']['J_mm4']-J
        print('ratio, independent_J, project_minus_independent_J, independent_tail_bound, thin_J_relative, thin_twist_relative, FD_J_relative:',
              ratio,J,diff,bound,m['thin_strip']['J_relative_error'],m['thin_strip']['twist_relative_error'],m['finite_difference']['J_relative_error'])
        assert -1e-13 < diff < bound + d['series_tail_bound_mm4']

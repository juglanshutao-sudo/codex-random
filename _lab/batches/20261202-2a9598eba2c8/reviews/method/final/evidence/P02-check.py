"""Dense independent checks and regeneration comparison. Supply the regenerated directory."""
import csv
from math import pi
from pathlib import Path
import sys
import numpy as np
from scipy.linalg import eigvalsh
from scipy.fft import dstn

def table(path):
    with path.open() as f: return list(csv.DictReader(f))
regen=Path(sys.argv[1])
for filename,fields in [("spectrum.csv",["spectral_radius","replay_ratio","lambda_min","lambda_max"]),
                         ("subspace.csv",["subspace_norm","replay_gain","single_mode_max","low_output_norm"])]:
    baseline=table(Path("evidence")/filename); new=table(regen/filename)
    assert len(baseline)==len(new)
    err=max(abs(float(x[k])-float(y[k])) for x,y in zip(baseline,new) for k in fields)
    assert err<1e-9
    print(filename,len(new),"max deviation in listed physical columns",err)
witness=np.load(regen/"worst-mix.npz");u=witness["initial"];tu=witness["after"]
d=dstn(u,type=1,norm="ortho")
low_norm=np.linalg.norm(d[:15,:15]);gain=np.linalg.norm(tu)/np.linalg.norm(u)
match=next(r for r in new if r["n"]=="31" and r["angle"]=="45" and r["method"]=="line-x")
assert low_norm<1e-12 and abs(gain-float(match["subspace_norm"]))<1e-11
print("SVD witness low block",low_norm,"gain",gain,"largest sampled single",match["single_mode_max"])
spect=table(regen/"spectrum.csv")
for stretch,angle,k,case in [(8,0,1,'mesh-8'),(1,22.5,64,'tensor-22.5'),(1,90,64,'tensor-90')]:
    n=7;z=np.deg2rad(angle);a=1+(k-1)*np.cos(z)**2;b=(1+(k-1)*np.sin(z)**2)/stretch**2;c=(k-1)*np.cos(z)*np.sin(z)/stretch
    off=np.diag(np.ones(n-1),1); I=np.eye(n); D=2*I-off-off.T; S=(off-off.T)/2
    X=np.kron(I,off+off.T);Y=np.kron(off+off.T,I)
    diag=2*(a+b)*np.eye(n*n)
    A=a*np.kron(I,D)+b*np.kron(D,I)-2*c*np.kron(S,S)
    for m,M in [('point',diag),('line-x',diag-a*X),('line-y',diag-b*Y)]:
        rho=max(abs(1-(2/3)*eigvalsh(A,M)))
        stored=next(r for r in spect if r['n']=='7' and r['case']==case and r['method']==m)
        assert abs(float(stored['spectral_radius'])-rho)<1e-10
        print(case,m,f'{rho:.12f}')

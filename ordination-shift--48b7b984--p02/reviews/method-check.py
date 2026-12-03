"""Independent Gram argument and tolerance witness. Argument: project directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

root=Path(sys.argv[1]).resolve()
def run(path,*args):
    result=subprocess.run([sys.executable,str(root/'ordination.py'),str(path),*map(str,args)],
                          capture_output=True,text=True,check=True)
    return json.loads(result.stdout)
def verify_gram(report):
    d=np.array(report['raw_distance'])
    n=len(d)
    j=np.eye(n)-np.ones((n,n))/n
    b=-0.5*j@(d*d)@j
    c=max(0,-np.linalg.eigvalsh(b).min())
    err=abs(c-report['c'])
    target_square=d*d+2*c*(1-np.eye(n))
    err=max(err,float(abs(target_square-np.square(report['target_distance'])).max()))
    for method in ['positive','lingoes']:
        x=np.array(report[method]['coordinates'])
        for sign in (1,-1):
            xx=x.copy()
            if xx.shape[1]: xx[:,0]*=sign
            g=xx@xx.T
            sq=g.diagonal()[:,None]+g.diagonal()[None,:]-2*g
            err=max(err,float(abs(sq-np.square(report[method]['map_distance'])).max()))
    return err

for name in ('triangle','cycle','witness','tetrahedron'):
    report=run(root/'data'/f'{name}.csv')
    print(name,'c',round(report['c'],10),'raw_spectral',np.round(report['raw_spectrum'],6).tolist(),'split',
          report['lingoes']['split_eigenspace'],'max_gram_sq_error',f'{verify_gram(report):.3g}')
    assert verify_gram(report)<1e-10
with tempfile.TemporaryDirectory() as temp:
    input_file=Path(temp)/'near-cycle.csv'
    input_file.write_text('sample,A,B,C,D\nA,0,1,2,1.0000000003\nB,1,0,1,2\nC,2,1,0,1\nD,1.0000000003,2,1,0\n')
    for tol in ('0','1e-12','1e-10','1e-8'):
        r=run(input_file,'-k',3,'--neighbor-tol',tol)
        sets=lambda seq: '/'.join(''.join(x) for x in seq)
        print('near_cycle tol',tol,'raw',sets(r['raw_neighbors']),'target',sets(r['target_neighbors']),
              'full_map',sets(r['lingoes']['neighbors']),'preserved',r['lingoes']['raw_neighbor_sets_preserved'],
              'full_target_stress',f"{r['lingoes']['full_stress_target']:.2e}")

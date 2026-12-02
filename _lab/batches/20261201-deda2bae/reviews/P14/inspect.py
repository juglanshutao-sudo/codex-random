"""Run from the frozen project. Expected values use scalar arithmetic."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def call(path,*args):
    return subprocess.run([sys.executable,'-B','run.py',str(path),'--json',*args],capture_output=True,text=True)

graph = dict(inputs=dict(x=[[[-2.0]],[[1.5]]],b=[[1,-1,2],[0,3,-2]],s=2,dead=13),nodes=[
    dict(id='z',op='sub',args=['b','x']),dict(id='sq',op='mul',args=['z','z']),
    dict(id='y',op='add',args=['sq','z']),dict(id='t',op='mul',args=['y','s']),
    dict(id='o',op='sum',args=['t'],axis=-2)],output='o')
seed=[[1,-2,3],[4,0,-1]]
direction=dict(x=[[[1]],[[2]]],b=[[1,-1,1],[2,1,2]],s=-1)
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'review.json'
    path.write_text(json.dumps(graph))
    p=call(path,'--seed',json.dumps(seed),'--direction',json.dumps(direction))
    assert p.returncode==0,p.stderr
    r=json.loads(p.stdout)
    gx=[0,0]
    gb=[[0,0,0],[0,0,0]]
    gs=0
    for i,x in enumerate([-2.0,1.5]):
        for j,row in enumerate(graph['inputs']['b']):
            for k,b in enumerate(row):
                z=b-x
                dz=seed[i][k]*(4*z+2)
                gx[i]-=dz
                gb[j][k]+=dz
                gs+=seed[i][k]*(z*z+z)
    exact=dict(x=[[[gx[0]]],[[gx[1]]]],b=gb,s=gs,dead=0)
    assert r['gradients']==exact
    ip = gx[0]+2*gx[1]-gs+sum(a*b for row,d in zip(gb,direction['b']) for a,b in zip(row,d))
    assert r['check']['reverse']==ip and abs(ip-r['check']['centered'])<1e-7
    traces={t['node']:t for t in r['trace']}
    assert [e['sum_axes'] for e in traces['z']['edges']]==[[0],[1,2]]
    left,right=traces['sq']['edges']
    assert left['parent']==right['parent']=='z' and right['before']==left['after']
    print('gradients',exact,'direction',r['check'],'sub sum_axes',[[0],[1,2]])
    print('direction present in JSON report?', 'direction' in r or 'direction' in r['check'])
    for source in ['{"inputs":{"x":[1,true]},"nodes":[],"output":"x","seed":[1,1]}','{"inputs":{"x":2,"x":4},"nodes":[],"output":"x"}']:
        path.write_text(source)
        out=call(path)
        print('ambiguous input',source,'returncode',out.returncode,'forward', json.loads(out.stdout)['forward'] if out.stdout else out.stderr)

import json,math,subprocess,sys,tempfile
from pathlib import Path
def call(path,*args,rc=0):
    p=subprocess.run([sys.executable,'-B','run.py',str(path),'--json',*args],text=True,capture_output=True)
    assert p.returncode==rc,(p.stdout,p.stderr)
    return json.loads(p.stdout) if not rc else p.stderr.strip()
with tempfile.TemporaryDirectory() as t:
    path=Path(t)/'g.json'
    x=[[-.1],[.9]];b=[.3,-.7];s=1.5
    nodes=[dict(id='z',op='add',args=['x','b']),dict(id='t',op='sin',args=['z']),dict(id='u',op='mul',args=['t','t']),dict(id='y',op='mul',args=['s','u'])]
    path.write_text(json.dumps(dict(inputs=dict(x=x,b=b,s=s,w=12),nodes=nodes,output='y')))
    seed='[[1,-2],[0,3]]'; direction='{"s":2,"x":[[0.5],[-1]]}'
    first=call(path,'--seed',seed,'--direction',direction,'--step','.00002','--jacobian')
    check=first['check'];assert check['direction']['w']==0 and check['direction']['b']==[0,0]
    assert call(path,'--seed',json.dumps(first['seed']),'--direction',json.dumps(check['direction']),'--step',str(check['step']),'--jacobian')==first
    j=first['jacobian'];assert j['shape']==[4,6] and j['passed']
    errors=[0.,0.]
    for r,(i,k) in enumerate(j['rows']):
        z=x[i][0]+b[k]
        for c,col in enumerate(j['columns']):
            n,ix=col['input'],col['index']
            if n=='s':value=math.sin(z)**2
            elif (n=='x' and ix==[i,0]) or (n=='b' and ix==[k]):value=s*math.sin(2*z)
            else:value=0.
            for a,kind in enumerate(['reverse','centered']):
                errors[a]=max(errors[a],abs(j[kind][r][c]-value))
    assert errors[0]<1e-14 and errors[1]<1e-8
    print('independent nonlinear Jacobian, 4x6, errors reverse/centered',errors,'identical report replay',check['direction'])
    print('repeated direction',call(path,'--seed',seed,'--direction','{"s":1,"s":2}',rc=2))
    print('bool seed',call(path,'--seed','[[1,true],[1,2]]',rc=2))

"""Independent binder-work counts and three input surfaces for normalized source lines."""
import json,sys,tempfile,subprocess
from pathlib import Path
tool=Path(sys.argv[1]).resolve()/'thunk.py'
def run(args,source=b''):
    r=subprocess.run([sys.executable,str(tool),'--json',*map(str,args)],input=source,capture_output=True)
    assert r.returncode==0,(r.returncode,r.stderr,r.stdout[:200])
    return json.loads(r.stdout)
src='(letrec ((x 5) (double (fn x (+ x x)))) (+ x (double (double (double (double (probe s 1)))))))'
for limit in (0,5000):
    doc=run(['--profile','--trace-limit',limit,'-e',src])
    xs=[r for r in doc['profile'] if r['binder']=='x']
    param=next(row for row in xs if row['name']['cells']>1)
    assert param['need']==dict(cells=4,forces=8,evaluations=4,hits=4)
    assert param['name']==dict(cells=15,forces=30,evaluations=30,hits=0)
    assert len(xs)==2 and xs[0]['site']!=xs[1]['site'] and param['extra_name_evaluations']==26
    assert [v['result'] for v in doc['runs']]==[21,21]
    if limit==0: original=doc['profile']
    else: assert original==doc['profile']
print('same lexical x parameter need/name counts',param,'shadowed x sites',[r['site'] for r in xs],'zero/full trace identical')
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'source.tl'
    for sep in ('\r','\r\n','\n'):
        s=sep.join(['; header','(letrec ((k 7))','   k)'])
        path.write_bytes(s.encode())
        for args,inp in [([],s.encode()),([path],b''),(['-e',s],b'')]:
            doc=run(args,inp)
            assert doc['source']==s
            for v in doc['runs']:
                assert v['result']==7
                f=next(e for e in v['trace'] if e['event']=='force')
                assert f['site']==[3,4]
print('newlines: 3 encodings x 3 interfaces x 2 strategies; result 7, force site 3:4, original source preserved')

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,json,copy,os
root=Path(sys.argv[1]).resolve()
def run(script,*params):
    p=subprocess.run([sys.executable,'-B',root/'src'/script,*params],text=True,capture_output=True,cwd=root)
    return p.returncode,(p.stdout+p.stderr).strip()
with TemporaryDirectory() as tmp:
    t=Path(tmp)
    for name in ('three','pair','offset','split','sealed','opened'):
        b=root/'examples'/(name+'.json'); dest=t/(name+'.json')
        code,summary=run('solve.py',b,'--out',dest);assert code==0,summary
        chk,out=run('check.py',b,dest);assert chk==0,out; print(name,summary.split('  ')[0],out)
        assert json.loads((root/'demo'/(name+'.json')).read_text())==json.loads(dest.read_text())
    b=root/'examples'/'three.json';cert=json.loads((t/'three.json').read_text())
    def reject(label,c):
        d=t/'changed';d.write_text(json.dumps(c));code,out=run('check.py',b,d);assert code==2 and 'Traceback' not in out;print(label,code,out)
    longer=copy.deepcopy(cert);r0=longer['steps'][0];longer['steps'][:0]=[r0,{'rod':r0['rod'],'after':'000:000:000'}];longer['distance']+=2;reject('longer but legal',longer)
    missing=copy.deepcopy(cert);del missing['lower_cut']['011:011:011'];reject('missing cut node',missing)
    bad=copy.deepcopy(cert);bad['steps'][0]['after']='001:000:000';reject('partial common pull',bad)
    seal=root/'examples'/'sealed.json';bad=json.loads((t/'sealed.json').read_text());bad['closure'].pop()
    d=t/'changed';d.write_text(json.dumps(bad));code,out=run('check.py',seal,d);assert code==2;print('missing closure',code,out)
    code,out=run('solve.py',b,'--limit','0','--out',d);assert code==3;print('budget',json.loads(d.read_text()))
    reject('budget to check',json.loads(d.read_text()))
    wider=dict(title='30',rows=[12,12,6],start=['0'*12,'0'*12,'0'*6],goal=['1'+'0'*11,'1'+'0'*11,'1'+'0'*5],latches={'first':[1,1,1]})
    q=t/'high.json';q.write_text(json.dumps(wider));code,out=run('solve.py',q,'--out',d);assert code==0;print('30-bit tiny component',run('check.py',q,d))
    wider['rows'][-1]=7;q.write_text(json.dumps(wider));code,out=run('solve.py',q);assert code==2;print('31 bits',code,out)
    q.write_text('{"title":"first","title":"last"}');print('duplicate',run('solve.py',q));assert run('solve.py',q)[0]==2
    q.write_text(b.read_text());s=t/'alias';s.symlink_to(q)
    print('aliased output (V1 should illustrate reported issue)',run('solve.py',q,'--out',s),run('solve.py',q)[0])

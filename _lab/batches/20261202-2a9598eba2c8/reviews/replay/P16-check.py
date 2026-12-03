from pathlib import Path
from fractions import Fraction as F
import subprocess,json
from math import prod
from tempfile import TemporaryDirectory
def run(*args, rc=0):
    p=subprocess.run(['python','cli.py',*map(str,args)],text=True,capture_output=True)
    assert p.returncode==rc,(p.returncode,p.stderr)
    return p.stdout if rc==0 else p.stderr
with TemporaryDirectory() as t:
    d=Path(t); source=d/'input.json';cert=d/'cert.json'
    A=list(range(1,13));B=[n-5 for n in range(12)];C=['-1/2',2,'5/4']
    problem={'expression':'iij,jk,j->ki','operands':[{'shape':[2,2,3],'values':A},{'shape':[3,4],'values':B},{'shape':[3],'values':C}]}
    source.write_text(json.dumps(problem))
    out=run('compare',source,'--json');cert.write_text(out);c=json.loads(out)
    expected=[sum(F(A[(i*2+i)*3+j]*B[j*4+k])*F(C[j]) for j in range(3)) for k in range(4) for i in range(2)]
    assert list(map(F,c['result']['values']))==expected
    print('expected',*[str(x) for x in expected])
    costs={'left':(48,16,24,51),'greedy':(30,16,6,33)}
    for direction,want in costs.items():
        totals=c['paths'][direction]['totals']; z=tuple(totals[k] for k in ['multiply','add','peak_intermediate','peak_live'])
        assert z==want; print(direction,z)
    print('certificate',run('verify',source,cert).strip())
    c['paths']['left']['steps'][0]['add']=1; cert.write_text(json.dumps(c))
    print('tamper',run('verify',source,cert,rc=2).strip())
    problem['operands'][2]['shape']=[2];source.write_text(json.dumps(problem))
    print('invalid',run('compare',source,rc=2).strip())
    problem={'expression':','.join(['']*32)+'->','operands':[{'shape':[],'values':[10**140]}]*32}
    source.write_text(json.dumps(problem));print('valid 32 scalars',run('compare',source,'--json',rc=2).strip())

"""Independent closed-form higher-order lazy program and source-site controls."""
from pathlib import Path
import subprocess,sys,json
p=Path(sys.argv[1]).resolve()/'thunk.py'
def run(source, *opts):
    return subprocess.run([sys.executable,str(p),'--json',*opts],input=source,text=True,capture_output=True)
for n in range(8):
    app='(probe seed 1)'
    for _ in range(n):
        app=f'(double {app})'
    # double's x is its parameter; closure calls use definition x, not caller shadow.
    source='(letrec ((x 5) (double (fn x (+ x x))) (adder (fn v (+ v x)))) (letrec ((x 700)) (adder '+app+')))'
    a=run(source,'--trace-limit','0')
    vs=json.loads(a.stdout)['runs']
    assert a.returncode==0 and all(v['result']==5+2**n for v in vs),vs
    assert [v['probes']['seed'] for v in vs]==[1,2**n]
print('P11 higher-order n=0..7 (16 runs): value=5+2**n and seed need=1/name=2**n; n=7',[(v['result'],v['probes'],v['steps']) for v in vs])
a=run('(letrec ((drop (fn x 2)) (a (probe A b)) (b a)) (drop a))')
print('P11 dormant cycle',[(v['result'],v['probes']) for v in json.loads(a.stdout)['runs']])
a=run((p.parent/'examples/diamond.tl').read_text())
d=json.loads(a.stdout)['runs'][0]
forces={r['demand']:r for r in d['trace'] if r['event']=='force'}
sites=[]
r=forces[4]
while True:
    sites.append([r['demand'],d['cells'][r['cell']]['name'],r['site']])
    if r['active'] is None: break
    r=forces[r['active']]
print('P11 initial diamond demand chain',sites)
for sep in ('\n','\r\n','\r'):
    a=run('; comment'+sep+'(+ 2 5)')
    out=json.loads(a.stdout)
    print('P11 comment line ending',repr(sep),a.returncode,out.get('error') or out['runs'][0]['result'])

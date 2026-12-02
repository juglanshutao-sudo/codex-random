"""Portable replay of the /root/p13 final-review probe. Run from the project root."""
import os
if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
import subprocess,itertools,json,math,sys
from pathlib import Path
from decimal import Decimal as D,getcontext
getcontext().prec=80
root=Path.cwd()
def run(*args, expect=0):
    result=subprocess.run([sys.executable,*map(str,args)],cwd=root,text=True,capture_output=True)
    assert result.returncode==expect,(args,result.stderr,result.stdout)
    return result.stdout
max_closure=max_err=0
for flow,(ch,cc),ua in itertools.product(['parallel','counter'],[('1e9','.001'),('.001','1e9')],['.000001','.001','.01']):
    r=json.loads(run('experiment.py','case','--flow',flow,'--ch',ch,'--cc',cc,'--ua',ua,'--cells',128))
    ratio=D('1e-12'); ntu=D(ua)/D('.001')
    if flow=='parallel':
        e=(1-(-ntu*(1+ratio)).exp())/(1+ratio)
    else:
        z=(-ntu*(1-ratio)).exp(); e=(1-z)/(1-ratio*z)
    target=float(D('.08')*e)
    h,c,v=[r[k] for k in ('Q_hot_W','Q_cold_W','Q_fv_W')]
    closure=max(abs(h-v),abs(c-v),abs(h-c))/v
    err=abs(v-target)/.08
    max_closure=max(max_closure,closure); max_err=max(max_err,err)
    assert abs(r['Q_ntu_W']-target)<3e-17 and closure<1e-11 and err<5e-6
    print(flow,ch,cc,ua,target,h,c,closure,err)
text=run('readout.py',100,20,60,60,'--step',.1,'--ua',700)
print(text.strip()); print(run('readout.py',20,10,20,10,'--step',1,'--ua',2).strip())
upper=D(700)*(D('80.1')-D('.1'))/(D('80.1').ln()-D('.1').ln())
assert f'{float(upper):.9g}' in text
run('readout.py',10,20,10,20,'--step',.1,'--ua',700,expect=2)
print('max closure rel',max_closure,'max FV error / Qmax',max_err)

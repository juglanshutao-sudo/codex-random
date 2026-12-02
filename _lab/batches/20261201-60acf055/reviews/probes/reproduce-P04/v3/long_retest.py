import csv, json, pathlib, subprocess, sys
from decimal import Decimal
from fractions import Fraction as F
src, out=map(pathlib.Path,sys.argv[1:])
out.mkdir(exist_ok=True)
def text(frac):
    return str(Decimal(frac.numerator))+'/'+str(Decimal(frac.denominator))
def decode(s):
    if '/' not in s:return F(Decimal(s))
    a,b=s.split('/');return F(int(Decimal(a)),int(Decimal(b)))
def study(d,version,exact=False):
    case=out/(version+'.json');case.write_text(json.dumps(d))
    dest=out/version
    cmd=[sys.executable,'-B',str(src/'alarm.py'),'study',str(case),'--out',str(dest)]
    if exact:cmd.append('--fractions')
    r=subprocess.run(cmd,text=True,capture_output=True); assert r.returncode==0,r.stderr
    bounds=json.loads((dest/'budget-interval.json').read_text())
    assert bounds['lower'] in r.stdout and bounds['upper'] in r.stdout
    with (dest/'calibration.csv').open() as f: rows=list(csv.DictReader(f))
    return bounds,rows,dest
base=dict(horizon=900,start=1,p0='0.00001',budget='0.1',up=1,down=1,cusum_thresholds=[1],run_thresholds=[1],probabilities=['0.00001'],lengths=[1],focus={'p':'0.00001','length':1})
target=1-F(99999,100000)**900
b,cal,d=study(base,'long-default')
assert decode(b['lower'])==target and len(b['lower'].split('/')[1])==4501
assert [r['threshold'] for r in cal]==['1','1'] and b['upper_inclusive']
b,cal,d=study({**base,'budget':b['lower']},'long-exact',True)
assert decode(b['lower'])==target
assert [r['threshold'] for r in cal]==['1','1']
for r in cal:assert decode(r['null_fa'])==target and decode(r['slack'])==0
with (d/'timeline.csv').open() as f:
    records=list(csv.DictReader(f))
    assert len(records)==3600 and all(decode(r['alive_after'])==1-target for r in records if int(r['t'])==900)
b,cal,d=study({**base,'budget':text(target-F(1,10**4500))},'long-below')
assert [r['threshold'] for r in cal]==['off','off'] and decode(b['upper'])==target and not b['upper_inclusive']
print('long default, re-entered exact lower, and one denominator unit below: all pass; 4,501-digit denominator and 3,600 exact probability timeline rows verified')

"""Differential tests. Upstream C and browser JS are separate implementations."""
import json, random, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'oracle'))
from reference import build, case, run

rng=random.Random(90011)
original=json.loads((ROOT/'evidence/v0-qmk.json').read_text())['cases']
cases=[v['session'] for v in original.values()]
for mode in ('default','strict'):
    for times in ([100,130,160],[100,110,140],[100,110,141]):
        exact=case(times,mode)
        for event in exact['events'][3:]: event['t']=260
        cases.append(exact)
nfixed=len(cases)
for _ in range(350):
    s=case([100,130,170],rng.choice(['default','strict']),rng.choice([True,False]))
    s['term']=rng.choice([1,3,10,40,90])
    if rng.randrange(4)==0: s['rules']=[{'keys':list('AB'),'action':'Esc'},{'keys':list('CD'),'action':'Tab'}]
    if rng.randrange(2): s['rules'].reverse()
    s['events']=[]; held=set(); t=0
    for i in range(25):
        t+=rng.choice([0,1,5,s['term'],s['term']+1])
        k=rng.choice('ABCDEX'); edge='up' if k in held else 'down'
        if edge=='up': held.remove(k)
        else: held.add(k)
        s['events'].append({'t':t,'key':k,'edge':edge})
    for k in sorted(held):
        s['events'].append({'t':t+1,'key':k,'edge':'up'})
    cases.append(s)
with tempfile.TemporaryDirectory() as d:
    build(d)
    js=json.loads(subprocess.run(['node',str(ROOT/'tests/run-engine.js')],input=json.dumps(cases),
                                     text=True,capture_output=True,check=True).stdout)
    for i,s in enumerate(cases):
        expected=run(d,s)
        if js[i]!=expected:
            raise AssertionError(json.dumps({'case':i,'session':s,'oracle':expected,'workbench':js[i]},indent=1))
print(json.dumps({'seed':90011,'fixed':nfixed,'random':len(cases)-nfixed,'compared':'ordered (ms, keycode, edge, origin)','matches':len(cases)}))

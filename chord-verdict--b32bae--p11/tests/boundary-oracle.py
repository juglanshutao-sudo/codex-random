"""Use complete C output, independently sweep every candidate millisecond in ±48."""
import json,sys,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'oracle'))
from reference import build,run,case

def shifted(s,idx,t):
    if t<0 or t>60000:return None
    edges=[{**e,'t':t if i==idx else e['t']} for i,e in enumerate(s['events'])]
    edges.sort(key=lambda e:e['t'])
    held=set()
    for e in edges:
        down=e['edge']=='down'
        if (e['key'] in held)==down:return None
        if down: held.add(e['key'])
        else: held.remove(e['key'])
    return {**s,'events':edges}
def sig(stream):
    return [(x['key'],x['edge'],x['kind']) for x in stream]
work=[]
for mode in ('default','strict'):
    for nested in (False,True):
        for times in ([100,130,170],[100,110,141]):
            s=case(times,mode,nested)
            for i in [0,1,2,3]:work.append({'s':s,'i':i})
rec=json.loads((ROOT/'examples/recording-rule-comparison.json').read_text())
for s in (rec['session'],rec['reference']['session']):
    for i in (1,2,4):work.append({'s':s,'i':i})
radius=48
js=json.loads(subprocess.run(['node','-e',
    "const fs=require('fs'),e=require('./engine.js');console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(x=>e.boundary(x.s,x.i,48))))"],
    cwd=ROOT,input=json.dumps(work),text=True,capture_output=True,check=True).stdout)
count=0;hits=0
with tempfile.TemporaryDirectory() as d:
    build(d)
    for trial,actual in zip(work,js):
        s=trial['s'];i=trial['i'];center=s['events'][i]['t'];lookup={}
        for t in range(center-radius,center+radius+1):
            alt=shifted(s,i,t)
            if alt:lookup[t]=run(d,alt);count+=1
        start=sig(lookup[center]);pairs=[]
        for t in sorted(lookup):
            if t+1 not in lookup:continue
            l=sig(lookup[t]);r=sig(lookup[t+1])
            if (l==start)==(r==start):continue
            end=t if l!=start else t+1
            pairs.append(((abs(end-center),end),[{'t':j,'output':lookup[j]} for j in (t,t+1)]))
        expected=min(pairs,key=lambda x:x[0])[1] if pairs else None
        assert actual==expected,(trial,expected,actual)
        hits+=actual is not None
print(json.dumps({'qmk_rev':'9f76541b29056150cf57d69569a14a59e13995c7','radius_ms':radius,'event_searches':len(work),
  'with_boundary':hits,'without_boundary':len(work)-hits,'valid_C_trials':count,'exact_matches':len(work)}))

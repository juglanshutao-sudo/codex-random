"""Audit the acquired leaf predictions, separately from JS's source selector."""
import itertools
import json
import subprocess
from pathlib import Path
from v0 import candidates

root=Path(__file__).resolve().parents[1]
payload=subprocess.check_output(['node','-e',"""
const m=require('./model'), c=require('./cases')[3], v=m.solutions(c);
console.log(JSON.stringify([c,v.map(h=>[h,[0,1,2].map(i=>m.sourceForLeaf(h,i))]),
  [0,1,2].map(i=>['A','B','C'].map(w=>m.filterByReceipt(v,i,w).length))]));
"""],cwd=root)
case,observed,counts=json.loads(payload)
rows=case['rows']
admitted={key for key,text in candidates(rows['A'],rows['B'],case['hand']) if text==(rows['C'],rows['D'])}
traces=[]
for h,actual in observed:
    key=(h['cp'],h['dp'],h['leaf'],h['donor'] or None)
    assert key in admitted
    # Construct the hypothetical clerk's ledger, replacing the entire leaf.
    ledger=[h['dp']]*6
    if h['leaf']>=0:
        start=h['leaf']*2
        ledger[start:start+2]=[h['donor']]*2
    expected=ledger[::2]
    assert expected==actual
    traces.append(expected)
assert len(observed)==len(admitted)==4
expected_counts=[[sum(t[i]==w for t in traces) for w in 'ABC'] for i in range(3)]
assert expected_counts==counts
pairs=[]
for a,b in itertools.combinations(range(4),2):
    distinct=[i+1 for i in range(3) if traces[a][i]!=traces[b][i]]
    assert distinct
    pairs.append(dict(a=a+1,b=b+1,separating_leaves=distinct))
print(json.dumps({'labels':'models in solver order, leaves 1–3, counts by A/B/C',
                  'leaf_sources':traces,'counts':counts,'pairs':pairs},ensure_ascii=False,indent=2))

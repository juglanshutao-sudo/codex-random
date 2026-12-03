"""Compare diagnosed branch certificates to the independent Python rules on every solvable state."""
import json
import subprocess
from collections import deque
from pathlib import Path
from oracle import analyze, initial, moves

root=Path(__file__).resolve().parents[1]
fixtures=json.loads((root/'evidence/v0/probe.json').read_text())
def encode(action):
    k,sale=action
    return ('R' if k else 'L')+('-' if sale is None else chr(65+sale))

def available(rules,state):
    _,racks,_,_=state
    for k in range(2):
        board=list(racks)
        board[k],board[k+1]=board[k+1],board[k]
        fired=[(x[0],x[1]+3-i) for i,x in enumerate(board) if x]
        yield encode((k,None))
        if all(d<=rules[n][1] for n,d in fired):
            for n,d in fired:
                if d>=rules[n][0]:
                    yield encode((k,n))
cases=[]
summary=[]
for i,fixture in enumerate(fixtures):
    rules=fixture['rules']
    solve=analyze(rules)
    start=initial(rules)
    frontier=deque([(start,[])])
    seen={start}
    count=0
    while frontier:
        parent,path=frontier.popleft()
        if parent[-1]==(1<<len(rules))-1:
            continue
        valid={encode(a):s for a,s in moves(rules,parent)}
        for action in available(rules,parent):
            child=valid.get(action)
            if child is None or solve(child) is None:
                cases.append([i,path+[action]])
                count+=1
            elif child not in seen:
                frontier.append((child,path+[action]))
                seen.add(child)
    summary.append(dict(book=i+1,solvable_states=len(seen),losing_edges=count))
script="""require('./engine.js');require('./levels.js');
const fs=require('node:fs');
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(cases.map(([i,h])=>Heatwork.diagnose(HeatworkLevels[i],h))));"""
proc=subprocess.run(['node','-e',script],input=json.dumps(cases),text=True,capture_output=True,check=True,cwd=root)
verified=json.loads(proc.stdout)
assert len(verified)==len(cases)
for (i,history),trace in zip(cases,verified):
    assert trace is not None and trace['beat']==len(history)
    assert trace['prefix']==history[:-1] and trace['actual']==history[-1]
    witness=trace['witness']
    assert witness[:len(history)-1]==history[:-1] and witness[len(history)-1]==trace['alternate']!=history[-1]
    rules=fixtures[i]['rules']
    state=initial(rules)
    for action in witness:
        state={encode(a):s for a,s in moves(rules,state)}[action]
    assert state[-1]==(1<<len(rules))-1
print(json.dumps(dict(books=summary,independently_replayed_witnesses=len(verified)),indent=2))

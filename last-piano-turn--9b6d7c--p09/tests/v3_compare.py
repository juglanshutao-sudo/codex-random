"""Oracle comparison using graph enumeration by empty 2×2 square sides."""
import json,subprocess
from enumerate import ROOT,graph,paths,load

def verify():
    actions=['U','R','D','L','T+','T-','K+','K-']
    cases=[]
    for i,l in enumerate(load()):
        e=graph(l['rows'])
        goal=tuple(map(tuple,l['goal']))
        remaining={node:len(moves) for node,moves in paths(e,goal).items()}
        for node,targets in e.items():
            choices=[]
            if node!=goal:
                for a in actions:
                    target=targets.get(a)
                    cost=remaining.get(target)
                    extra=None if cost is None else 1+cost-remaining[node]
                    choices.append([a,target is None,cost,extra])
            cases.append([i,node,remaining.get(node),choices])
    script="""
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const levels=vm.runInNewContext(fs.readFileSync('src/levels.js','utf8')+'; LEVELS');
const rules=require('./src/engine.js');
for(const [i,s,cost,choices] of JSON.parse(fs.readFileSync(0,'utf8'))){
  const r=rules.compare(levels[i],s);
  assert.equal(r.current,cost);
  assert.deepEqual(r.choices.map(o=>[o.action,Boolean(o.blocked.length),o.remaining,o.extra]),choices);
}
"""
    subprocess.run(['node','-e',script],cwd=ROOT,input=json.dumps(cases),text=True,check=True)
    print('Independent oracle matches',len(cases),'oriented poses,',sum(len(c[3]) for c in cases),'candidate moves, including',sum(c[2] is None for c in cases),'unreachable poses and 5 terminal poses.')
if __name__=='__main__':verify()

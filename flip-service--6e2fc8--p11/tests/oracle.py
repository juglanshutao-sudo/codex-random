"""Check JavaScript route witnesses against a separate array-state Python BFS."""
import json
import subprocess
from pathlib import Path
from probe import build

ROOT = Path(__file__).resolve().parents[1]
def check():
    sources = [build(n) for n in range(3,7)]
    states = [list(s) for source in sources for s in source]
    program = """
    import fs from 'node:fs';
    import {shortest} from './engine.mjs';
    const states=JSON.parse(fs.readFileSync(0,'utf8'));
    console.log(JSON.stringify(states.map(shortest)));
    """
    run = subprocess.run(["node","--input-type=module","-e",program],cwd=ROOT,
        input=json.dumps(states),capture_output=True,text=True,check=True)
    routes=json.loads(run.stdout)
    for start, moves in zip(states,routes,strict=True):
        s=tuple(start)
        assert len(moves)==sources[len(s)-3][s]
        for k in moves:
            assert 1<=k<=len(s)
            s=tuple(-s[k-i-1] if i<k else v for i,v in enumerate(s))
        assert s==tuple(range(1,len(s)+1))
    print(f"Exact route length and replay endpoint matched independent BFS on all {len(states):,} signed states for 3–6 plates.")
if __name__=="__main__": check()

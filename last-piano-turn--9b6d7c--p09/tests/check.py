from enumerate import ROOT, graph, load, enumerate_all
import json,subprocess
def flatten(s): return ','.join(str(n) for p in s for n in p)
js=json.loads(subprocess.check_output(['node',str(ROOT/'tests/engine.cjs'),'edges']))
for l,product in zip(load(),js):
    oracle={flatten(s):{a:flatten(t) for a,t in targets.items()} for s,targets in graph(l['rows']).items()}
    assert oracle==product, l['title']
    print(l['title'],len(oracle),'directed poses;',sum(map(len,oracle.values())),'legal edges match')
assert enumerate_all()==json.loads((ROOT/'evidence/v0-search.json').read_text())
subprocess.run(['node',str(ROOT/'tests/engine.cjs')],check=True)

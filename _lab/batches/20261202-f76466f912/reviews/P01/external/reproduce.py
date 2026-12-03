"""Run under Python, with cwd set to the pinned project snapshot."""
import itertools as it
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import numpy as np

def run(*args):
    return json.loads(subprocess.check_output([sys.executable, '-B', 'aftershock.py', *args]))
example = 'examples/bridge.json'
base = json.loads(Path(example).read_text())
tags = base['treatments']
actions = defaultdict(list)
for (j,g),(k,h) in it.combinations(base['blocks'].items(),2):
    for x,y in it.product(set(g)-set(h),set(h)-set(g)):
        groups = base['blocks'].copy()
        groups[j] = [y if t == x else t for t in g]
        groups[k] = [x if t == y else t for t in h]
        key = tuple(sorted(tuple(sorted(v)) for v in groups.values()))
        actions[key].append((j,x,k,y))

def trial(treatments, blocks):
    pairs = list(it.combinations(treatments,2))
    mins = {p:len(blocks)+1 for p in pairs}
    for mask in range(1 << len(blocks)):
        cl = {x:{x} for x in treatments}
        for i,group in enumerate(blocks):
            if mask & (1<<i): continue
            union = set().union(*(cl[x] for x in group))
            for x in union: cl[x] = union
        for x,y in pairs:
            if y not in cl[x]: mins[x,y]=min(mins[x,y],mask.bit_count())
    return mins
rank=Counter()
robust=0
for design, moves in actions.items():
    mins=trial(tags,design)
    critical=min(mins.values())
    rank[critical]+=1
    if critical >= 2: robust+=len(moves)
    cut=run('cut',example,'--swap',*moves[0],'--pair','A','D','--all-pairs','--json')
    assert {tuple(z['pair']):z['minimum_lost_blocks'] for z in cut['all_pair_certificates']} == mins
front=run('frontier',example,'--pair','A','D','--json')
assert (sum(map(len, actions.values())),len(actions),rank[2],robust)==(front['legal_exchanges'],front['distinct_designs'],front['robust_designs'],front['robust_actions'])==(54,23,18,36)
print('Over all 23 exchange outcomes: 345 pair-cuts checked vs 2944 subset component partitions; breakdown histogram', sorted(rank.items()), 'robust actions 36/54')
err=0.
for swap,expected in (([],1),(['--swap','B2','C','B5','E'],3)):
    audit=run('audit',example,'--pair','A','D',*swap,'--json')
    for c in audit['cases']:
        groups=[v for b,v in audit['blocks'].items() if b!=c['lost']]
        X=np.array([[int(i==s) for i in tags]+[int(b==k) for k in range(len(groups))] for b,g in enumerate(groups) for s in g],float)
        for row in c['pairs']:
            u,v=row['pair']; d=np.zeros(X.shape[1]);d[tags.index(u)]=1;d[tags.index(v)]=-1
            weights=np.linalg.lstsq(X.T,d,rcond=None)[0]
            estimable=np.linalg.norm(X.T@weights-d)<1e-10
            assert estimable == (row['variance_factor'] is not None)
            if estimable: err=max(err,abs(weights@weights-float(Fraction(row['variance_factor']))))
    cert=run('cut',example,'--pair','A','D',*swap,'--all-pairs','--json')
    assert cert['cut_certificate']['minimum_lost_blocks']==expected
assert err<1e-10
print('Observation-level unbiased contrast least-squares oracle: 240 estimability checks; max variance error',err)
keys=['all_pair_certificates','design_breakdown_number','most_vulnerable_pairs']
with TemporaryDirectory() as tmp:
    def verify(label,report,success):
        target=Path(tmp)/'report.json';target.write_text(json.dumps(report))
        p=subprocess.run([sys.executable,'-B','verify_cut.py',example,str(target),*swap],capture_output=True,text=True)
        assert (p.returncode==0)==success,(label,p.stdout,p.stderr)
        print(label, 'exit',p.returncode,(p.stdout or p.stderr).strip())
    for bits in range(8):
        subset={k:v for k,v in cert.items() if k not in keys or bits & (1<<keys.index(k))}
        verify('presence '+format(bits,'03b'),subset,bits in (0,7))
    for key,wrong in ((keys[0],cert[keys[0]][1:]),(keys[1],0),(keys[2],[])):
        verify('incorrect '+key,{**cert,key:wrong},False)
    d=json.loads(json.dumps(cert));d[keys[0]][0]['cut_blocks']=[];verify('corrupt member cut',d,False)
    d=json.loads(json.dumps(cert));d['cut_certificate']['block_disjoint_paths'][0]['treatments'][0]='Z';verify('corrupt selected path',d,False)

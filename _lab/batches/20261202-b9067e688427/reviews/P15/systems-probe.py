"""Run with Python 3, SymPy and the path to move-sieve."""
import json, pathlib, random, subprocess, sys, tempfile
from sympy.combinatorics import Permutation, PermutationGroup
root=pathlib.Path(sys.argv[1]).resolve()
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(root/'sieve.py'),*map(str,args)],capture_output=True,text=True)
def array(n,rng):
    a=list(range(n));rng.shuffle(a);return a
def call(obj,inp,proof):
    inp.write_text(json.dumps(obj))
    result=cli('solve',inp,'--save',proof)
    assert result.returncode==0,result
    report=json.loads(result.stdout)
    checked=cli('check',inp,proof);assert report==json.loads(checked.stdout)
    return report
rng=random.Random(20261215)
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d);inp=p/'input.json';proof=p/'proof.json'
    states={'reachable':0,'unreachable':0}
    for i in range(26):
        n=rng.randrange(4,8); labels=[str(j) for j in range(n)]
        moves=[array(n,rng) for _ in range(rng.choice([1,2,2]))]
        group=PermutationGroup([Permutation(g) for g in moves]);target=array(n,rng) if i%3 else moves[0]
        obj={'points':labels,'moves':{str(j):[labels[k] for k in g] for j,g in enumerate(moves)},'target':[labels[k] for k in target]}
        report=call(obj,inp,proof);states[report['status']]+=1
        assert report['order']==group.order() and (report['status']=='reachable')==group.contains(Permutation(target))
        if report.get('playback_complete'):
            board=list(range(n))
            for step in report['steps']:
                move=moves[int(step['move'])]
                board=[(move if step['direction']==1 else [move.index(k) for k in range(n)])[j] for j in board]
            assert board==target
    print("26 physical puzzle CLI solve/save/check round trips agree with SymPy:",states)
    inp.write_text((root/'examples/square.json').read_text())
    assert cli('solve',inp,'--save',proof).returncode==0
    bad=json.loads(proof.read_text());bad['words'][1]=['then',0,1];proof.write_text(json.dumps(bad))
    test=cli('check',inp,proof);assert test.returncode==2 and not test.stdout
    print('changed forward/self DAG ref:',test.returncode,test.stderr.strip())
    for budget in range(99,141):
        one=cli('solve',inp,'--budget',budget,'--steps',0)
        two=cli('solve',inp,'--budget',budget,'--steps',32)
        if one.returncode==0 and two.returncode==3:
            print('same completed proof, budget',budget,': --steps 0 ->',one.returncode,json.loads(one.stdout)['status'],
                  '; --steps 32 ->',two.returncode,two.stderr.strip());break
    labels=list(map(str,range(12))); moves={'turn':labels[1:]+labels[:1],'swap':[labels[1],labels[0],*labels[2:]]}
    report=call({'points':labels,'moves':moves,'target':labels[::-1]},inp,proof)
    print('12-point reverse: visible',len(report['steps']),'complete',report['playback_complete'],'program ids',report['program'],'default report fields',sorted(report))

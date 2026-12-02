# P14 · systems and teaching-workflow review

Reviewer /root/p13 (P13 author, no work on P14). Frozen V1 at 54b9aac07bd4e58834ec235371ae9d53a22c90a6, read at /workspace/review60/V1-P14. CPython 3.12.14. Criteria were canonical graph semantics across orders, skipped-level counting, full distinguishing assignments, controlled failure, actionable CLI and durable output. I read ledger.py, oracle.py, tests, the saved report and CLI transcript.

## Observations
- The core result met the cases checked. For a 4-variable mux compared with a second independently specified predicate, I checked all 24 orders, 1,152 root/assignment combinations, 232 individual suffix counts and 24 first distinguishing assignments. An irrelevant variable moved through the order. Replaying each exported node against all suffix assignments agreed with its local count.
- In a 4,096-variable case, a variable positioned at level 2,048 had exactly 2^4095 models; the complete witness had only its required bit set. At 501 prefix negations and 2,000 nested parentheses the equivalence test completed. With Apply cache limited to one entry, all 24 runs reported resource_limit and omitted equivalence and counterexample fields.
- Six shipped test methods passed. The provided three-variable oracle matched 12,288 truth values. The genuine regenerated text transcript and JSON report were byte-identical to their shipped files (SHA-256 eee8e2729005e3d619ae1285a515fc97bf597d4daf9fda7a97ed82cb6e250074 and 26206cf388273eb38d1ef0deeff21481f40ae5039963af1248ec3d4e6ec9c88b).
- **P14-S1**. In the normal CLI, quoted `--order "y, x"` with declared x,y fails with “variable lists must contain ASCII identifiers” and exit 2. The split tokens include a leading space after a delimiter; both input variable names are legal. A student copying a conventional comma-separated permutation gets a misleading name error. Owner /root/p14. Trim whitespace on each CLI permutation item, while retaining duplicate, empty-field and completeness checks.
- **P14-S2**. Running the console on its saved release-gate.report.json returns exit 2 (“expected an object with variables, left, right, and optional orders”). The saved artifact carries a complete assignment and roots; the current reader accepts only case files. It is possible to verify this by hand, and the generator checks the witness before writing. A learner receiving an exported report has no command to check its saved contents independently or edit a witness bit and evaluate the two source formulas. A distinct report-check or assignment-evaluation entry point would close this workflow gap with the dd reference. Owner /root/p14. Recommended deepening, separate from the original graph correctness checks.
- No blocking semantic error found in the tested V1 scope. These bounded checks do not constitute a general proof or a user study.

## Reproduction
From the frozen project directory:

~~~sh
python -B -m unittest -v
python -B oracle.py
python -B evidence/reproduce.py > /tmp/review-60-system-P14/reproduce.txt
cmp evidence/cli-v1.txt /tmp/review-60-system-P14/reproduce.txt
python -B ledger.py examples/release-gate.json --format json > /tmp/review-60-system-P14/release.json
cmp evidence/release-gate.report.json /tmp/review-60-system-P14/release.json
python -B ledger.py evidence/release-gate.report.json
python -B /tmp/review-60-system-P14/probe.py /workspace/review60/V1-P14
~~~

The independent checker below is reproduced in full so the temporary path can be recreated in a fresh checkout.

~~~python
from itertools import permutations, product
import json
import subprocess
import sys
from pathlib import Path

base=Path(sys.argv[1])
def run(d,*args,code=0):
    p=subprocess.run([sys.executable,'-B',str(base/'ledger.py'),'-','--format','json',*args],input=json.dumps(d),text=True,capture_output=True)
    assert p.returncode == code, (p.returncode,p.stderr)
    return json.loads(p.stdout) if p.stdout else p.stderr.strip()

variables=list('abcd')
case={'variables':variables,'left':'(a & b) | (!a & d)','right':'b & d | !a & !b','orders':list(permutations(variables))}
report=run(case)
probes=rows=0
for r in report['runs']:
    def output(v):
        a,b,c,d=[v[k] for k in variables]
        l=b if a else d
        right=(b and d) or (not a and not b)
        return l,right,l!=right
    order=r['order']
    nodes={i['id']:i for i in r['nodes']}
    def walk(root, ass):
        while root>1:
            node=nodes[root]
            root=node['high'] if ass[node['variable']] else node['low']
        return root
    full=[dict(zip(order,bits)) for bits in product((0,1),repeat=4)]
    for index,side in enumerate(('left','right','difference')):
        model=[walk(r['roots'][side]['id'],v) for v in full]
        assert model==[output(v)[index] for v in full]
        assert sum(model)==int(r['roots'][side]['models'])
        probes+=len(model)
    witness=next(v for v in full if output(v)[2])
    assert r['counterexample']['assignment']==witness
    assert (r['counterexample']['left'],r['counterexample']['right'])==output(witness)[:2]
    for node in nodes.values():
        level=node['level']
        local=order[level:]
        count=sum(walk(node['id'],dict(zip(local,bits))) for bits in product((0,1),repeat=len(local)))
        assert int(node['suffix_models'])==count
        rows+=1
print(f"24 orders: {probes} independent root truth values, {rows} node suffix counts, 24 total counterexamples pass")
large={'variables':['q'+str(i) for i in range(4096)],'left':'q2048','right':'0'}
r=run(large)['runs'][0]
assert int(r['roots']['left']['models'])==2**4095
assert list(r['counterexample']['assignment'].values()).count(True)==1
print('4096-variable universe: middle variable has 2^4095 models, one required true witness bit')
deep={'variables':['x'],'left':'!'*501+'('*2000+'x'+')'*2000,'right':'!x'}
assert run(deep)['runs'][0]['equivalent']
print('501 negations and 2000 nested parentheses: equivalent to !x')
cap=run(case,'--max-cache','1',code=3)['runs']
assert all(r['status']=='resource_limit' and 'counterexample' not in r and 'equivalent' not in r for r in cap)
print('cache limit 1: 24 resource-limit outcomes, no false counterexamples')
valid={'variables':['x','y'],'left':'x','right':'y'}
print('quoted --order "y, x":',run(valid,'--order','y, x',code=2))
~~~

## V3 final retest · accepted

Reviewer /root/p13, frozen b279258709e2f123e33b61387970dc95c48d7bea at /workspace/review60/V3-P14. I reviewed the ledger.py changes, replay.py, the V3 transcript and the new regression tests. The original generator and output schema are compatible, with replay provided by a separate entry point. The workflow now meets both V1 findings.

- **P14-S1 closed.** The literal permutation ` y , x ` produced [y,x]. Empty, duplicate, internal empty and excess names still returned exit 2.
- **P14-S2 closed.** I opened the immutable V1 release-gate report using V3 replay. It recovered the saved witness (L=0,R=1), showed a four-model difference count from the level-gap derivation, and matched the unchanged source archive. I supplied all 16 assignments, including non-witnesses, for both orders. All 96 exposed decision paths returned the independently expected terminal and used the supplied branch bit at each printed node.
- V3 rejected four separately modified fields (edge in undisplayed run, witness assignment, numeric statistic with boolean type, and noncanonical model-count string), plus a duplicate node key. All returned exit 2, even when inspection targeted the other run.
- The V1 four-variable mux oracle and budget/large/deep boundaries still pass. All 11 provided tests passed and the independent three-variable table oracle again checked 12,288 values. The V1 transcript remained reproducible. The new V3 transcript regenerated byte-for-byte (SHA-256 92ddb289be013693ec87b04d3aca5e5e0a368ea718c254563b5c68385ee8a5be).
- Acceptance applies to the bounded CLI, recorded JSON and tested exact Boolean semantics. Source attribution or file authenticity is outside the report's internal-consistency check.

Commands run from the final frozen directory:

~~~sh
python -B -m unittest -v
python -B oracle.py
python -B evidence/replay_session.py > /tmp/review-60-system-P14/replay-v3.txt
cmp evidence/replay-v3.txt /tmp/review-60-system-P14/replay-v3.txt
python -B evidence/reproduce.py > /tmp/review-60-system-P14/v3-legacy.txt
cmp evidence/cli-v1.txt /tmp/review-60-system-P14/v3-legacy.txt
python -B /tmp/review-60-system-P14/v3.py /workspace/review60/V3-P14
~~~

The V3 checker reuses the V1 probe above through the declaration of valid, then replaces the original final rejection assertion with this block. The original frozen V1 report and separate final checkout are the two inputs.

~~~python
assert run(valid,'--order',' y , x ')['runs'][0]['order']==['y','x']
for bad in ('x,','x, x','x,,y','x,y,z'):
    assert run(valid,'--order',bad,code=2)
print('S1 comma whitespace and malformed permutation regression passed')
from copy import deepcopy
from hashlib import sha256
import re
tmp=Path(__file__).resolve().parent
archive=base.parent/'V1-P14'/'evidence/release-gate.report.json'
original=archive.read_bytes()
def replay(path,*args,code=0):
    o=subprocess.run([sys.executable,'-B',str(base/'replay.py'),str(path),*args],capture_output=True,text=True)
    assert o.returncode==code,(o.returncode,o.stderr)
    return o.stdout if code==0 else o.stderr
with_count=replay(archive,'--run','1','--count','difference')
assert 'L=0 R=1 XOR=1' in with_count and '= 4 models' in with_count
saved=json.loads(original)
assignment=tmp/'row.json'
for run_number in (1,2):
    for bits in product((False,True),repeat=4):
        row=dict(zip(('logged','signed','waiver','complete'),bits))
        l=row['complete'] and (row['signed'] or row['waiver'])
        r=(row['complete'] and row['signed']) or row['waiver']
        assignment.write_text(json.dumps(row))
        actual=replay(archive,'--run',str(run_number),'--assignment',str(assignment))
        for side,want in [('left',l),('right',r),('difference',l!=r)]:
            route=next(line for line in actual.splitlines() if side+' path: ' in line)
            assert route.endswith(' '+str(int(want))),route
            for name,v in re.findall(r'\[(\w+)=(\d)\]',route):
                assert row[name]==bool(int(v))
print('S2 original V1 archive reopens; 96 graph paths across 32 chosen assignments match manual source rules')
corrupted=tmp/'damaged.json'
for path,value in [(('runs',1,'nodes',0,'high'),999),(('runs',0,'counterexample','assignment','waiver'),False),
                   (('runs',1,'cache_entries'),False),(('runs',1,'roots','left','models'),'06')]:
    obj=deepcopy(saved)
    parent=obj
    for key in path[:-1]: parent=parent[key]
    parent[path[-1]]=value
    corrupted.write_text(json.dumps(obj))
    err=replay(corrupted,'--run','1',code=2)
    assert str(path[-1]) in err
corrupted.write_text(original.decode().replace('"suffix_models":','"suffix_models":"900", "suffix_models":',1))
assert 'duplicate' in replay(corrupted,code=2)
assert archive.read_bytes()==original
print('corruption: forged hidden-run edge, witness assignment, cache type, model count, duplicate nested key rejected; archive intact')
~~~

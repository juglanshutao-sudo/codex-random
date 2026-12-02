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

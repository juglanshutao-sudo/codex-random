# Causal Post final independent acceptance

Reviewer `/root/review_systems`, 2026-12-02 UTC, coordinator-frozen revision `4237a47`, CPython 3.12.14. Accepted. Snapshot restoration preserves observable release order and substantially reduces the transient allocations reported in the [V1 review](P13-systems.md). This assessment covers the documented deterministic fixed-member simulator.

## Restore allocation and reference behavior

From an isolated copy I ran all 9 tests, the 16-seed four-node event-set comparison, the V1 reverse-order memory probe and scaling.py. All 2,164 generated operations and independent restarts still matched. The isolated restore now peaked at 0.17, 0.31 and 0.66 MiB for 100, 200 and 400 broadcasts. The same measurement at V1 gave 2.36, 8.99 and 36.56 MiB. The project’s separate 400-message comparison reproduced 79,800 scan checks and 399 dependency wakeups. Its full-trace peak remained 38,101,472 bytes. Retained user-requested trace frames and the application's global audit still have their documented costs. The measurements refer to Python allocations on this host.

```sh
d=/tmp/r003-systems
mkdir -p "$d/fin13"
cp *.py "$d/fin13/"
cp -r examples evidence "$d/fin13/"
cd "$d/fin13"
python3 -B -m unittest -v
python3 -B scaling.py
python3 -B "$d/p13.py"
python3 -B "$d/p13-mem.py"
```

The two independent scripts referenced above are printed in the V1 report. Source fingerprints of the final audited project follow.

```text
4aab03cc071eb0451dca139e5c504fc5d236d5bbf32796c42e609b98bf5a6909  engine.py
d807b66634f6aa6608fe5749c1a5d4c19c638281b41bed09f9dac6b54bdb73ca  scenario.py
b954cbf61d36095e58a3dff9b804e72c3191f82e4114a7428a3fff0d854802e5  oracle.py
ba5837184b861fdaae6706d6a9629d1bbf888a890b4560eab9a6418103cc3aa7  scaling.py
```

## Multiple origins, priority changes and recovery

I used six nodes. P:1 and Q:1 each require A:1 and B:1. R:1 also requires P:1. An event-set oracle enumerated all 120 possible arrival orders at C. Each order was stopped and restored at each of six boundaries, checking every release sequence, the complete final log and the empty indexes. All 720 combinations agreed. In the CLI scenario, C received R, P and Q first, then A, then B. The final arrival delivered B:1, P:1, R:1, Q:1. R had waited the longest and became eligible only after P, so it took precedence over the already eligible Q.

The standalone Python probe below additionally runs the reported ordering through the real CLI.

```python
from itertools import permutations
from pathlib import Path
import json, subprocess, sys
sys.path.insert(0,str(Path.cwd()))
from scenario import load_scenario, snapshot, restore
d=Path('/tmp/r003-systems')
names=['A','B','P','Q','R','C']
a,b,p,q,r=[f'{n}:1' for n in names[:-1]]
def post(n):
    return {'op':'post','at':n,'text':'hello'}
def arr(n,m):
    return {'op':'arrive','at':n,'id':m}
prefix=[post('A'),post('B')]
for n in ('P','Q'): prefix.extend([arr(n,a),arr(n,b),post(n)])
prefix += [arr('R',a),arr('R',b),arr('R',p),post('R')]
req={a:set(),b:set(),p:{a,b},q:{a,b},r:{a,b,p}}
for order in permutations((r,p,q,a,b)):
    pending=[]; logs=[]; expected=[]
    for m in order:
        pending.append(m); seen=[]
        while (n:=next((i for i in pending if req[i]<=set(logs)),None)):
            pending.remove(n); logs.append(n);seen.append(n)
        expected.append(seen)
    arrivals=[arr('C',m) for m in order]
    for cut in range(6):
        lab,frames=load_scenario({'nodes':names,'steps':prefix+arrivals[:cut]})
        check=restore(json.loads(json.dumps(snapshot(lab))))
        frames+= [check.apply(step) for step in arrivals[cut:]]
        assert [f['delivered'] for f in frames[len(prefix):]]==expected
        assert check.net.nodes['C'].log==logs
        assert not any((check.net.nodes['C'].remaining,check.net.nodes['C'].waiting,check.net.nodes['C'].held,check.net.nodes['C'].arrival_order))
order=(r,p,q,a,b)
case={'nodes':names,'steps':prefix+[arr('C',m) for m in order]}; path=d/'fin13-order.json'
path.write_text(json.dumps(case))
res=json.loads(subprocess.check_output([sys.executable,'-B','causal_post.py','run',path,'--json']))
print('120 arrival permutations x 6 restart cuts, CLI final release:',res['trace'][-1]['delivered'])
assert res['trace'][-1]['delivered']==[b,p,r,q]
```

"""Compare browser rules with independently enumerated rankings and a worst-case strategy."""
from itertools import product
from pathlib import Path
from collections import Counter
import json, subprocess, sys
sys.dont_write_bytecode = True
import spike

ROOT = Path(__file__).resolve().parent
DUMP = """
const C=require('./council');
const audits=C.pool.map(w=>[w,Array.from({length:9},(_,i)=>C.tally(w,i)),C.orders.map(a=>C.result(w,a).level)]);
let s=C.newState(3179);
function check(t){if(!t)throw Error('state transition failed');}
check(C.saveValid(s));
for(let i=0;i<3;i++){
  for(let q=0;q<9;q++){
    const before=C.remaining(s);
    const changed=C.ask(s,q);
    check(C.remaining(s)===before-Number(changed));
    check(!C.ask(s,q));check(C.saveValid(s));
  }
  check(C.remaining(s)===0);
  C.assign(s,0,1);check(new Set(s.draft).size===3);check(s.draft[0]===1);
  check(C.file(s));check(!C.file(s));check(!C.ask(s,8));check(!C.assign(s,1,2));
  check(C.saveValid(JSON.parse(JSON.stringify(s))));check(C.next(s));
}
check(s.ended&&C.saveValid(s)&&!C.next(s));
check(!C.saveValid({...s,act:8}));
console.log(JSON.stringify({audits,scenes:C.scenes.map(s=>[s.opening,s.motions])}));
"""
runtime = json.loads(subprocess.check_output(['node','-e',DUMP], cwd=ROOT))
expected = []
for world in spike.valid:
    scores = []
    for proposal in spike.orders:
        ranks = [rank.index(item) for rank, item in zip(world, proposal)]
        signed = sum(rank <= 1 for rank in ranks)
        scores.append(2 if signed == 3 and ranks.count(0) >= 2 else 1 if signed >= 2 else 0)
    expected.append([[spike.orders.index(o) for o in world],
                     [spike.count(world,q) for q in spike.questions],scores])
assert expected == runtime['audits']
totals = Counter(v for _,_,points in expected for v in points)
assert set(totals) == {0,1,2}
assert len({tuple(row[1]) for row in expected}) == len(expected)
hearings = []
for act,(opening,budget) in enumerate(runtime['scenes'],1):
    histogram, uncertain = Counter(), 0
    for target in range(len(spike.valid)):
        pool = tuple(i for i in range(len(spike.valid))
                     if all(spike.answers[i][q] == spike.answers[target][q] for q in opening))
        paid = 0
        while True:
            _, action, kind = spike.strategy(pool)
            if kind == 'file':
                assert action in spike.charters[target]
                assert all(action in spike.charters[i] for i in pool)
                assert paid <= budget
                histogram[paid] += 1
                uncertain += len(pool) > 1
                break
            pool = tuple(i for i in pool if spike.answers[i][action] == spike.answers[target][action])
            paid += 1
    hearings.append(dict(act=act, opening=opening, allowance=budget,
                         maximum_paid=max(histogram), paid_histogram=dict(sorted(histogram.items())),
                         proofs_with_multiple_profiles=uncertain))
report=dict(verified_worlds=len(expected),questions_per_world=9,charters_per_world=6,
            classifications=dict(sorted(totals.items())), guaranteed_hearings=hearings)
print(json.dumps(report,indent=2))

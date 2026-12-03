from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import random
from support import setup, cli, save

here = Path(__file__).resolve().parent
src = setup(here)

def instance(pairs, slots):
    return {'slots': slots, 'keys': [dict(id='键'+str(i), at=list(pair)) for i,pair in enumerate(pairs)]}

def baseline(case, report):
    previous = {}
    for i, entry in enumerate(case['keys']):
        prefix = case['keys'][:i+1]
        choices = [tuple(set(row['at'])) for row in prefix]
        feasible = [assignment for assignment in product(*choices) if len(set(assignment)) == len(assignment)]
        if not feasible:
            assert len(report['steps']) == i and report['failure']['key'] == entry['id']
            slots = set(entry['at'])
            while True:
                linked = [row for row in prefix if slots.intersection(row['at'])]
                extended = set(slot for row in linked for slot in row['at'])
                if slots == extended:
                    break
                slots = extended
            witness = report['failure']['component']
            assert set(witness['slots']) == slots and set(witness['keys']) == {row['id'] for row in linked}
            assert witness['deficit'] == len(linked)-len(slots) > 0
            assert report['unattempted'] == [row['id'] for row in case['keys'][i+1:]]
            break
        best = min(sum(previous[row['id']] != dest for row,dest in zip(prefix[:-1], assignment)) for assignment in feasible)
        step = report['steps'][i]; assert len(step['moves']) == best
        for move in step['moves']:
            assert previous[move['key']] == move['from'] and move['to'] not in previous.values()
            previous[move['key']] = move['to']
        assert step['to'] not in previous.values(); previous[entry['id']]=step['to']
        assert tuple(previous[row['id']] for row in prefix) in feasible
    assert previous == {row['key']:row['slot'] for row in report['table']}

with TemporaryDirectory(dir=here) as name:
    temp=Path(name); inp=temp/'input.json'; out=temp/'report.json'
    case=instance([(2,4),(1,2),(0,1),(0,0),(7,8),(4,4),(2,7)],9)
    save(inp,case); result=cli(src,'run.py','place',inp); assert result.returncode==0
    report=json.loads(result.stdout); save(out,report); baseline(case,report)
    print('reviewer case',json.dumps(case,ensure_ascii=False)); print(result.stdout)
    r=cli(src,'run.py','replay',inp,out); assert r.returncode==0; print(r.stdout)
    for change in ('deficit','omitted-branch','moved-key','bool-slot','suffix'):
        altered=deepcopy(report)
        if change=='deficit': altered['failure']['component']['deficit']+=1
        elif change=='omitted-branch': altered['failure']['component']['keys'].pop()
        elif change=='moved-key': altered['steps'][3]['moves'][0]['key']='other'
        elif change=='bool-slot': altered['steps'][0]['to']=True
        else: altered['unattempted']=[]
        save(out,altered); print(change); assert cli(src,'run.py','check',inp,out).returncode==2
    tie=instance([(1,0)],2); save(inp,tie); genuine=json.loads(cli(src,'run.py','place',inp).stdout)
    print('tie producer',genuine['steps']); genuine['steps'][0]['to']=0;genuine['table'][0]['slot']=0;save(out,genuine)
    r=cli(src,'run.py','check',inp,out);print('equal-length alternative acceptance',r.returncode,r.stdout.strip())
    rng=random.Random(31329); success=failed=0
    for trial in range(120):
        slots=rng.randrange(1,9); case=instance([(rng.randrange(slots),rng.randrange(slots)) for _ in range(rng.randrange(0,slots+4))],slots)
        r=cli(src,'run.py','place','-',stdin=json.dumps(case),transcript=False); assert r.returncode==0
        obj=json.loads(r.stdout);baseline(case,obj)
        if obj['failure']: failed+=1
        else: success+=1
    print('independent endpoint enumeration: seed 31329,',success,'successful cases,',failed,'with Hall witness')

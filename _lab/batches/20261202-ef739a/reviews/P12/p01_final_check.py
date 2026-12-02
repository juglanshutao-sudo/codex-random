"""Run from the frozen V3 P12 tree."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import copy
import json
import subprocess
import sys
sys.path.insert(0, str(Path.cwd()))
from turnpike import SearchWork, reconstruct, solve, verify


def gaps(ruler):
    return tuple(sorted(y-x for x,y in combinations(ruler, 2)))


def cli(*args, expected):
    finished = subprocess.run([sys.executable, "-B", "turnpike.py", *map(str,args)],
                              text=True, capture_output=True)
    assert finished.returncode == expected, (args, finished)
    return json.loads(finished.stdout) if finished.stdout else finished.stderr


def main():
    oracle = defaultdict(set)
    width = 18
    for inside in combinations(range(1,width), 5):
        ruler = (0,*inside,width)
        reflected = tuple(width-x for x in reversed(ruler))
        oracle[gaps(ruler)].add(min(ruler,reflected))
    total = [0,0]
    improved = 0
    for bag, expected in oracle.items():
        nodes=[]
        for merge in (False,True):
            work=SearchWork()
            actual=set(reconstruct(list(bag),work=work,merge_reflections=merge))
            assert actual == expected and work.pending == 0
            nodes.append(work.states)
        assert nodes[1] <= nodes[0]
        improved+=nodes[1]<nodes[0]
        total=[x+y for x,y in zip(total,nodes)]
    print(f"width 18, seven marks: 6188 rulers, {len(oracle)} bags, {improved} strict reductions; states {total}")
    bag=[1,1,3]
    with TemporaryDirectory() as temp:
        root=Path(temp)
        f=root/"bag.json"
        g=root/"report.json"
        f.write_text(json.dumps(bag))
        incomplete=cli("solve",f,"--max-states",0,expected=3)
        assert incomplete['solutions']==[] and incomplete['search']['pending']==1
        g.write_text(json.dumps(incomplete))
        assert cli("verify",f,g,expected=3)['status']=="partial_report"
        complete=cli("solve",f,"--max-states",1,expected=0)
        assert complete["status"]=="complete" and complete["solutions"]==[]
        g.write_text(json.dumps(complete))
        assert cli("verify",f,g,"--max-states",0,expected=0)['verified']
        print("unsatisfiable [1,1,3]: solver incompleteness at 0, proof at 1; independent endpoint proof at 0")
        source=Path("examples/homometric.json")
        b=json.loads(source.read_text())
        partial=None
        for budget in range(1,64):
            result=solve(b,max_states=budget)
            if result['status']=='incomplete' and len(result['solutions'])==1:
                partial=result
                break
        assert partial is not None
        g.write_text(json.dumps(partial))
        outcome=cli("verify",source,g,expected=3)
        assert outcome['feasible_witnesses']==1 and not outcome['verified']
        forged=copy.deepcopy(partial)
        forged['solutions'][0]['pairs'][0][-1]+=1
        g.write_text(json.dumps(forged))
        assert 'witness' in cli("verify",source,g,expected=2)
        partial['status']='complete'
        g.write_text(json.dumps(partial))
        assert cli("verify",source,g,"--max-states",0,expected=3)['status']=='incomplete'
        assert 'omits' in cli("verify",source,g,expected=2)
        full=solve(b)
        g.write_text(json.dumps(full))
        assert cli("verify",source,g,expected=0)['canonical_solutions']==2
        print(f"Bloom search cut at {budget}: one honest witness, tampered witness and false-complete report discriminated; legacy report passed")


if __name__ == "__main__":
    main()

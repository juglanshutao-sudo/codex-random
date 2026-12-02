"""Timestamped oracle execution and targeted cache-restoration regression."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys,itertools
from oracle import geometry,inspect
from plate_layout.core import Problem,normalize_spec
from plate_layout.feasibility import initialize
E=Path(__file__).resolve().parent;P=E.parents[2]
start=datetime.now(timezone.utc).isoformat()
p=subprocess.run([sys.executable,str(E/'oracle.py')],cwd=P,capture_output=True,text=True,timeout=120)
receipt=dict(argv=[sys.executable,str(E/'oracle.py')],cwd=str(P),started=start,
    ended=datetime.now(timezone.utc).isoformat(),exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,
    note='Repeated fresh to preserve a timestamped process receipt; unique oracle-case count remains 99.')
(E/'oracle-command.json').write_text(json.dumps(receipt,indent=2)+'\n')
assert p.returncode==0,receipt
raws=json.loads((P/'evidence/v3/oracle-inputs.json').read_text())
results=[]
for case in (93,108,112):
    raw=raws[case];geo=geometry(raw);r,c,_,eligible,units,fixed=geo
    valid=checked=0
    for positions in itertools.permutations(eligible,len(units)):
        layout=[-1]*(r*c)
        for u,pos in enumerate(positions):layout[pos]=u
        valid+=inspect(raw,layout,geo)['valid'];checked+=1
    assert valid==0
    for mode in ('auto','csp'):
        actual=initialize(Problem(normalize_spec(raw)),case,20000,5000000,mode)
        assert actual['status']=='infeasible' and actual['backtracks']>=1,actual
        results.append(dict(author_fixture_case=case,input=raw,independently_enumerated=checked,
            independently_feasible=valid,strategy=mode,result=actual))
(E/'targeted-backtracking.json').write_text(json.dumps(dict(reviewer='/root/review_ops',
    provenance='Author fixture inputs selected to exercise complete backtracking; truth freshly recomputed by reviewer physical oracle, not author result.',
    completed_utc=datetime.now(timezone.utc).isoformat(),runs=results),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(outcome='pass',timestamped_oracle_cases=99,targeted_backtracking_runs=len(results)),indent=2))

"""Review-only oracle for positive 3-class margins and one forbidden cell at N=4."""
import sys
from collections import defaultdict
from itertools import combinations_with_replacement
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from margin import Infeasible, audit, hits, read_case, scores

groups=defaultdict(list)
for labels in combinations_with_replacement(range(9),4):
    table=tuple(labels.count(i) for i in range(9))
    rows=tuple(sum(table[i:i+3]) for i in (0,3,6))
    cols=tuple(sum(table[j::3]) for j in range(3))
    if min(rows+cols)>0:
        groups[rows,cols].append(table)

checked=empty=0
ex=None
for (rows,cols),tables in sorted(groups.items()):
    for z in range(9):
        data=dict(labels=list('ABC'),actual=list(rows),predicted=list(cols),
                  cells=[dict(actual='ABC'[z//3],predicted='ABC'[z%3],max=0)])
        case=read_case(data)
        valid=[t for t in tables if t[z]==0]
        if not valid:
            try: scores(case)
            except Infeasible: empty+=1; continue
            raise AssertionError(data)
        res=scores(case)
        traces=[sum(t[::4]) for t in valid]
        assert res['minimum']['correct']==min(traces) and res['maximum']['correct']==max(traces)
        for key in ('minimum','maximum'):
            assert tuple(sum(res[key]['table'],[])) in valid
        widths=[]
        for j in range(9):
            bycount=defaultdict(list)
            for t,tr in zip(valid,traces): bycount[t[j]].append(tr)
            widths.append(max(max(ts)-min(ts) for ts in bycount.values()))
        a=audit(case)
        assert widths==[c['worst_width'] for c in a['all_candidates']]
        checked+=1
        b=a['max_diagonal_baseline']
        if ex is None and b['worst_width']>min(widths) and z//3!=z%3 and b['actual']!='ABC'[z//3]:
            ex=data,b,a['best_cells'],valid
print('Feasible constraint sets:',checked,'infeasible:',empty)
print('Counterexample:',ex)

# Every individual row and column has a neighbor, yet the first two rows compete
# for the single available slot of column A. No local per-cell test can catch it.
bad=dict(labels=list('ABC'),actual=[1,1,1],predicted=[1,1,1],cells=[
    dict(actual=r,predicted=c,max=0) for r in 'AB' for c in 'BC'])
try: scores(read_case(bad))
except Infeasible as e: print('Hall obstruction correctly rejected:',e)
else: raise AssertionError('false feasibility')
deg=scores(read_case(dict(labels=['A'],actual=[7],predicted=[7])))
assert deg['minimum']['kappa'] is None and deg['minimum']['correct']==7
print('Degenerate agreement correctly returned with null kappa.')

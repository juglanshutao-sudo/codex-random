"""Independent physical-well oracle for final P07 review; no solver truth helpers."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import itertools,json,random,sys,math

E=Path(__file__).resolve().parent;P=E.parents[2]
sys.path.insert(0,str(P))
from plate_layout.core import normalize_spec,Problem,solve,DesignError
from plate_layout.feasibility import initialize

def geometry(raw):
    plate=raw['plate']
    r,c=({96:(8,12),384:(16,24)}[plate['format']] if 'format' in plate else (plate['rows'],plate['columns']))
    def row(i):
        text='';i+=1
        while i:i,d=divmod(i-1,26);text=chr(65+d)+text
        return text
    names=[row(i)+str(j+1) for i in range(r) for j in range(c)]
    blocked=set(raw.get('reserved',[]))|{w for q in raw.get('controls',[]) for w in q['wells']}
    edge=raw.get('edge_exclusion',0)
    eligible=[i for i,w in enumerate(names) if w not in blocked and min(i//c,r-1-i//c,i%c,c-1-i%c)>=edge]
    units=[dict(sample_id=s['sample_id'],treatment=s['treatment'],biological_replicate=s['biological_replicate'],technical_replicate=rep)
           for s in raw.get('samples',[]) for rep in range(1,s.get('technical_replicates',1)+1)]
    fixed={names.index(q['well']):next(i for i,u in enumerate(units) if u['sample_id']==q['sample_id'] and u['technical_replicate']==q['technical_replicate']) for q in raw.get('fixed_samples',[])}
    return r,c,names,eligible,units,fixed

def inspect(raw,layout, prepared=None):
    r,c,names,eligible,units,fixed=prepared or geometry(raw)
    n=len(units);cons=raw.get('constraints',{});es=set(eligible)
    structural=(len(layout)==r*c and all(type(u) is int and -1<=u<n for u in layout)
       and sorted(u for u in layout if u>=0)==list(range(n))
       and all(u<0 or pos in es for pos,u in enumerate(layout))
       and all(layout[pos]==u for pos,u in fixed.items()))
    if not structural:return {'valid':False,'structural':False}
    te=be=0
    counts={kind:Counter() for kind in ('tr','tc','br','bc')}
    for pos,u in enumerate(layout):
        if u<0:continue
        row,col=divmod(pos,c);t=units[u]['treatment'];b=(t,units[u]['biological_replicate'])
        for kind,g,a in [('tr',t,row),('tc',t,col),('br',b,row),('bc',b,col)]:counts[kind][(g,a)]+=1
        for rr,cc in ((row+1,col),(row,col+1)):
            if rr>=r or cc>=c:continue
            j=rr*c+cc;v=layout[j]
            if v<0:continue
            same=units[v]['treatment']==t;te+=same;be+=same and units[v]['biological_replicate']==b[1]
    hard=te*cons.get('no_adjacent_treatment',False)+be*cons.get('no_adjacent_biological',False)
    for kind,full in [('tr','treatment_per_row'),('tc','treatment_per_column'),('br','biological_per_row'),('bc','biological_per_column')]:
        cap=cons.get('max_'+full)
        if cap is not None:hard+=sum(max(0,k-cap) for k in counts[kind].values())
    totals=Counter(u['treatment'] for u in units);m=max(1,len(eligible));den=max(1,n)
    rowloss=sum((Fraction(counts['tr'][(g,a)])-Fraction(count*sum(i//c==a for i in eligible),m))**2 for g,count in totals.items() for a in range(r))/den
    colloss=sum((Fraction(counts['tc'][(g,a)])-Fraction(count*sum(i%c==a for i in eligible),m))**2 for g,count in totals.items() for a in range(c))/den
    weights=dict(row=1,column=1,adjacent_treatment=.35,adjacent_biological=1);weights.update(raw.get('weights',{}))
    objective=weights['row']*float(rowloss)+weights['column']*float(colloss)+(weights['adjacent_treatment']*te+weights['adjacent_biological']*be)/den
    return dict(valid=hard==0,structural=True,hard=hard,row_loss=float(rowloss),column_loss=float(colloss),
                adjacent_treatment_pairs=te,adjacent_biological_pairs=be,objective=objective,
                biological_units=len({(u['treatment'],u['biological_replicate']) for u in units}))

def check_plan(plan):
    raw=plan['spec'];p=geometry(raw);result=plan['result'];checks=[]
    def compare(layout,metrics,hard_required=True):
        actual=inspect(raw,layout,p)
        assert actual['structural'] and (not hard_required or actual['valid']),actual
        for key in ('row_loss','column_loss','adjacent_treatment_pairs','adjacent_biological_pairs','objective','biological_units'):
            assert math.isclose(actual[key],metrics[key],rel_tol=1e-10,abs_tol=1e-10),(key,actual[key],metrics[key])
        checks.append(actual)
    compare(result['layout'],result['metrics'])
    for candidate in result['candidates']:
        if candidate['feasible']:compare(candidate['layout'],candidate['metrics'])
        if 'initial_layout' in candidate:
            actual=inspect(raw,candidate['initial_layout'],p)
            assert actual['structural'] and actual['hard']==candidate['initial_hard_violations']
            assert math.isclose(actual['objective'],candidate['initial_objective'],rel_tol=1e-10,abs_tol=1e-10)
            if candidate['initialization']['status']=='feasible':assert actual['valid']
    return checks

def generated(i,rng):
    r,c=rng.choice([(2,3),(2,4),(3,3)])
    holes=[];controls=[]
    if r*c==9:holes=['B2']
    if i%4==0:holes+=['A1'] if 'A1' not in holes else []
    if i%7==0:controls=[{'control_id':'blank','kind':'blank','wells':[f'{chr(64+r)}{c}']}]
    eligible=[f'{chr(65+row)}{col+1}' for row in range(r) for col in range(c) if f'{chr(65+row)}{col+1}' not in holes+[w for k in controls for w in k['wells']]]
    n=min(len(eligible),8 if i%16==0 else rng.randrange(2,7))
    groups=2 if i%3==0 else 3
    samples=[dict(sample_id=f's{u}',label='重复显示名',treatment='ABC'[u%groups if i%3==0 else rng.randrange(groups)],
                  biological_replicate=str(rng.randrange(2)+1),technical_replicates=1) for u in range(n)]
    cons=dict(no_adjacent_treatment=i%3!=1,no_adjacent_biological=i%3!=0)
    if i%2==0:cons['max_treatment_per_row']=rng.randrange(1,c+1)
    if i%5==0:cons['max_treatment_per_column']=rng.randrange(1,r+1)
    if i%4==1:cons['max_biological_per_row']=1
    if i%6==1:cons['max_biological_per_column']=1
    fixed=[]
    if i%3==0 and n:fixed=[dict(sample_id='s0',technical_replicate=1,well=rng.choice(eligible))]
    return dict(name=f'Independent case {i}',plate=dict(rows=r,columns=c),samples=samples,reserved=holes,
                controls=controls,fixed_samples=fixed,constraints=cons,
                weights=dict(row=.75,column=1.25,adjacent_treatment=.4,adjacent_biological=1.2))

def run():
    rng=random.Random(7072026);matrix=[];total=0;backtracked=0;forced=0;pruned=0
    raws=[generated(i,rng) for i in range(96)]
    # Two explicit split records share a biological group; actual fixed unit is the second technical replicate.
    raws.append(dict(name='split biological identity',plate=dict(rows=2,columns=3),samples=[
        dict(sample_id='split1',treatment='A',biological_replicate='one',technical_replicates=2),
        dict(sample_id='split2',treatment='A',biological_replicate='one',technical_replicates=1),
        dict(sample_id='other',treatment='B',biological_replicate='one',technical_replicates=2)],
        fixed_samples=[dict(sample_id='split1',technical_replicate=2,well='A2')],
        constraints=dict(no_adjacent_biological=True,max_biological_per_row=2)))
    raws.append(dict(name='edge controls',plate=dict(rows=4,columns=4),edge_exclusion=1,
         controls=[dict(control_id='blank',kind='blank',wells=['A1'])],reserved=['C3'],
         samples=[dict(sample_id='A',treatment='A',biological_replicate='one',technical_replicates=2),
                  dict(sample_id='B',treatment='B',biological_replicate='one',technical_replicates=1)],
         constraints=dict(no_adjacent_treatment=True)))
    raws.append(dict(name='empty',plate=dict(rows=2,columns=3),samples=[],constraints=dict(no_adjacent_biological=True)))
    for case,raw in enumerate(raws):
        geo=geometry(raw);r,c,_,eligible,units,fixed=geo
        free=[u for u in range(len(units)) if u not in fixed.values()];positions=[v for v in eligible if v not in fixed]
        valid=0;best=None;witness=None;checked=0
        for cells in itertools.permutations(positions,len(free)):
            layout=[-1]*(r*c)
            for pos,u in fixed.items():layout[pos]=u
            for pos,u in zip(cells,free):layout[pos]=u
            checked+=1
            metrics=inspect(raw,layout,geo)
            if metrics['valid']:
                valid+=1
                if best is None or metrics['objective']<best:best=metrics['objective'];witness=layout
        total+=checked
        p=Problem(normalize_spec(raw));runs=[]
        for mode in ('auto','csp'):
            result=initialize(p,case+311,100000,50000000,mode)
            assert result['status']==('feasible' if valid else 'infeasible'),(case,raw,valid,result)
            if valid:assert inspect(raw,result['layout'],geo)['valid']
            backtracked+=result['backtracks']>0;pruned+=result['prunes'];forced+=result['capacity_forced_domains']
            runs.append(dict(mode=mode,result=result))
        try:
            exact=solve(raw,seed=case,method='exact')
            assert valid and math.isclose(exact['metrics']['objective'],best,abs_tol=1e-10),(case,exact,best)
            assert inspect(raw,exact['layout'],geo)['valid']
            exact_result=dict(status='optimal',objective=exact['metrics']['objective'])
        except DesignError as e:
            assert not valid and e.code=='proven_infeasible',(case,raw,valid,e.code,str(e))
            exact_result=dict(status=e.code,message=str(e))
        matrix.append(dict(case=case,input=raw,assignments=checked,feasible_assignments=valid,optimal_objective=best,witness=witness,
                           initialization_runs=runs,exact_result=exact_result))
    summary=dict(cases=len(raws),assignments=total,feasible_cases=sum(x['feasible_assignments']>0 for x in matrix),
                 infeasible_cases=sum(x['feasible_assignments']==0 for x in matrix),initialization_runs=2*len(raws),
                 runs_with_backtracking=backtracked,total_prunes=pruned,capacity_forced_domains=forced,outcome='pass')
    (E/'independent-oracle.json').write_text(json.dumps(matrix,ensure_ascii=False,indent=2)+'\n')
    (E/'oracle-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':run()

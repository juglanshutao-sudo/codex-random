"""Run CLI round trips, independent boundary checks and deterministic evidence comparison."""
import csv
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from drum import anchored_layouts, read_case, replay, wait

root = Path(__file__).resolve().parent

def call(*args):
    return subprocess.run([sys.executable, *map(str,args)], cwd=root, capture_output=True, text=True)

with tempfile.TemporaryDirectory() as d:
    temp = Path(d)
    assert call('v0.py').stdout == (root/'evidence/v0.json').read_text()
    recreated = temp/'new'
    result = call('study.py','--out',recreated)
    assert result.returncode == 0, result.stderr
    for item in recreated.iterdir():
        original = root/'evidence'/item.name
        read_bytes = lambda p: gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
        assert read_bytes(original) == read_bytes(item), item
    print(result.stdout,end='')
    for slug in ('counterflow','fork','full','balanced'):
        with gzip.open(recreated/(slug+'.csv.gz'),'rt') as f:
            cases = list(csv.DictReader(f))
        data = read_case(root/'examples'/(slug+'.json'))
        results = json.loads((recreated/'summary.json').read_text())[slug]
        assert len(cases)==results['placements']
        # Re-open raw path measurements and recover the exact trained set and test range.
        scores = lambda profile,row:sum(freq*int(row[k]) for k,freq in data['profiles'][profile].items())
        least = min(scores('train',row) for row in cases)
        winners = [row for row in cases if scores('train',row)==least]
        remaining = [scores('holdout',row) for row in winners]
        assert len(winners)==results['ties']
        assert [min(remaining), max(remaining)]==results['tie_ranges']['holdout']
    ticks, out = temp/'ticks.csv', temp/'result.json'
    args = ('drum.py','examples/counterflow.json','--phase','3','--strategy','source','--trace','reverse',
            '--output',out,'--ticks',ticks)
    assert call(*args).returncode == 0
    for artifact, name in [(out,'reopened.json'),(ticks,'replay.csv')]:
        assert artifact.read_bytes()==(root/'evidence'/name).read_bytes()
    run=json.loads(out.read_text())['replay']
    with ticks.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==run['ticks']+1 and rows[-1]['state']=='boundary'
    assert run['startup']==5 and run['wait']==34 and run['ticks']==45
    for option, value in [('--phase','8'),('--train','unknown'),('--trace','bad')]:
        assert call('drum.py','examples/counterflow.json',option,value).returncode==2
    invalid = temp/'bad.json'
    for body in ['{}','{"slots":1,"slots":2}', 'null','[2]']:
        invalid.write_text(body)
        assert call('drum.py',invalid).returncode==2
    assert call(*args).returncode==0
    checks=0
    for slots in (1,4,8):
        for src in range(slots):
            for dst in range(slots):
                for extra in (0,1,slots-1,slots,2*slots+1):
                    a='A'; b='A' if src==dst else 'B'
                    case={'slots':slots,'instructions':{a:extra}}
                    layout={a:src,b:dst}
                    for phase in range(slots):
                        got=replay(case,layout,[a,b],phase)
                        assert got['wait']==wait(case,layout,a,b)
                        assert got['startup']==(src-phase)%slots
                        assert got['ticks']==got['startup']+1+extra+got['wait']
                        checks+=1
    print('boundary / phase checks',checks)
    print('raw evidence, ties, CLI failure/recovery and exported CSV/JSON: passed')

# Re-open independently generated tick-oracle path costs. Exhaust all 11 mixtures for
# each layout. Their maximum regret must equal the published continuous-simplex value.
from collections import Counter
raw_sweep = list(csv.DictReader((root/'evidence/mixtures.csv').open()))
with (root/'evidence/minimax-ticks.csv').open() as stream:
    robust_frames = list(csv.DictReader(stream))
summary = json.loads((root/'evidence/summary.json').read_text())
grid_checks = 0
for slug, analysis in summary.items():
    with gzip.open(root/'evidence'/(slug+'.csv.gz'),'rt') as stream:
        rows = list(csv.DictReader(stream))
    case=read_case(root/'examples'/(slug+'.json'))
    paths=list(case['paths'])
    layouts=[tuple(int(row[k]) for k in case['instructions']) for row in rows]
    pairs=[(int(row[paths[0]]),int(row[paths[1]])) for row in rows]
    worst=[0]*len(rows)
    mix_rows=[r for r in raw_sweep if r['case']==slug]
    for p in range(11):
        totals=[p*a+(10-p)*b for a,b in pairs]
        floor=min(totals)
        for i,score in enumerate(totals): worst[i]=max(worst[i], score-floor)
        model=analysis['mix_scan'][p]
        first=totals.index(floor)
        assert (floor,totals.count(floor),layouts[first],pairs[first])==(
            model['floor'],model['ties'],tuple(model['layout'].values()),tuple(model['waits']))
        for r in (row for row in mix_rows if int(row['first_count'])==p):
            key=r['strategy']
            index=first if key=='refit' else layouts.index(tuple(analysis['layouts'][key].values()))
            assert (int(r['batch_wait']),int(r['batch_regret']))==(totals[index],totals[index]-floor)
        grid_checks+=len(rows)
    minimax=analysis['minimax']
    best=min(worst)
    winners=[i for i,s in enumerate(worst) if s==best]
    assert best==10*minimax['worst_regret'] and len(winners)==minimax['primary_ties']
    profiles=Counter(pairs[i] for i in winners)
    assert profiles=={tuple(p['waits']):p['count'] for p in minimax['primary_patterns']}
    second=min(sum(pairs[i]) for i in winners)
    finalists=[i for i in winners if sum(pairs[i])==second]
    assert len(finalists)==minimax['secondary_ties']
    assert min(layouts[i] for i in finalists)==tuple(minimax['layout'].values())
    for path,trace in case['paths'].items():
        frames=[r for r in robust_frames if r['case']==slug and r['path']==path]
        observed=sum(r['state']=='wait' for r in frames)
        assert observed==minimax['selected_waits'][paths.index(path)]
        assert frames[-1]['state']=='boundary' and int(frames[-1]['head'])==0
    print(slug,'minimax',best//10,'ties',len(winners),'secondary',len(finalists))
assert summary['full']['minimax']['primary_patterns']==[
    {'waits':[9,0],'count':2},{'waits':[9,8],'count':317}]
mixed=call('drum.py','examples/full.json','--mix','2,8','--strategy','robust')
mixed=json.loads(mixed.stdout)
assert mixed['training']=='@mix' and mixed['profiles']['@mix']['exact']['wait']==mixed['mix_scan'][2]['floor']
for bad in ('2','0,0','2,-1','3,no','1,1000001'):
    assert call('drum.py','examples/full.json','--mix',bad).returncode==2
print('raw replay mixture comparisons:',grid_checks,'with endpoint regrets, tie sets and CLI mix verified')

# Exercise the generic simplex solver beyond the two-path teaching displays.
case=read_case(root/'examples/balanced.json')
case['paths']['double']=list('ABACBA')
for freq in case['profiles'].values():
    freq['double']=2
with tempfile.TemporaryDirectory() as t:
    input_path=Path(t)/'three.json'
    input_path.write_text(json.dumps(case),encoding='utf-8')
    output=call('drum.py',input_path,'--mix','1,0,3','--strategy','robust')
    assert output.returncode==0,output.stderr
    report=json.loads(output.stdout)
    costs=[[replay(case,l,trace,0,capture=False)['wait'] for trace in case['paths'].values()]
           for l in anchored_layouts(case)]
    max_losses=[0]*len(costs)
    for a in range(5):
        for b in range(5-a):
            c=4-a-b
            totals=[a*x+b*y+c*z for x,y,z in costs]
            lower=min(totals)
            max_losses=[max(old,score-lower) for old,score in zip(max_losses,totals)]
    assert min(max_losses)==4*report['minimax']['worst_regret']
    assert max_losses.count(min(max_losses))==report['minimax']['primary_ties']
    assert report['mix_scan']==[]
    print('3-path simplex: 15 four-loop profiles independently replayed; minimax and ties matched')

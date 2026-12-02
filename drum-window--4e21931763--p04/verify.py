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
    for slug in ('counterflow','fork','full'):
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

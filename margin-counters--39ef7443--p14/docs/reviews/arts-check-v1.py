"""Run against the frozen project root; compare direct CLI transcripts and physical sheets."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import tempfile


def run(*args, rc=0):
    result=subprocess.run(['python','counters.py',*map(str,args)],capture_output=True,text=True)
    assert result.returncode==rc,(args,result.stdout,result.stderr)
    return result.stdout.strip() if rc==0 else result.stderr.strip()


with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    for name in ('first','last'):
        result=run('tree',f'examples/19x13-{name}.json','m2')
        print(name,result)
    print(run('verify','examples/1206x604.json','--complete'))
    print(run('verify','examples/3x3-overflow.json','--complete',rc=2))
    start=d/'s.json'; detail=d/'o.json'
    run('start',7,7,'--side',3,'-o',start)
    run('finish',start,'-o',detail)
    claim=json.loads(detail.read_text())['claim']
    counts=Counter(tuple(x) for x in claim['counters'].values())
    assert counts=={(2,2):3,(0,0):1} and claim['value']==49
    print('overflow',counts, 'independent tally',sum(n*2**(i+j) for (i,j),n in counts.items()))
    run('card',detail,d/'small','--pdf')
    for name,key in [('board','终局时每种格值至多留一枚'),('counters','最高格仍有两枚时，保留两枚')]:
        assert key in (d/'small'/f'{name}.svg').read_text()
        print('small printed',key)
    print('PDF pages and size')
    print('\n'.join(line for line in subprocess.check_output(['pdfinfo',d/'small'/'packet.pdf'],text=True).splitlines()
                    if 'Pages:' in line or 'Page size:' in line))
    hand='examples/seven/exchange.json'
    for seed in (1,3):
        rec=d/f'seed{seed}.json'
        run('finish',hand,'--seed',seed,'-o',rec)
        print(run('verify',rec,'--complete'))
        run('card',rec,d/f'card{seed}')
    comparison=run('compare',d/'seed1.json',d/'seed3.json')
    assert 'same origin groups: False' in comparison
    print(comparison)
    for fn in ('board.svg','counters.svg'):
        identical=(d/'card1'/fn).read_bytes()==(d/'card3'/fn).read_bytes()
        assert identical
        print(fn,'byte identical',identical)
    # Reopen a serialized mid-game copy and reject a plausible, numerically
    # conserving jump that skipped two cells along the same diagonal.
    run('fork',hand,'--at',3,'-o',d/'handoff.json')
    print(run('verify',d/'handoff.json'))
    bad=json.loads(Path(hand).read_text())
    bad['steps'][1]={'slide':'o0.2','to':[2,0]}
    (d/'bad.json').write_text(json.dumps(bad))
    print(run('verify',d/'bad.json',rc=2))

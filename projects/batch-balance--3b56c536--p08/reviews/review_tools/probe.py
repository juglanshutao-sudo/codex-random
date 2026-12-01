"""Run from the P08 archive. Compare CLI classifications to independent powerset products."""
import csv, json, subprocess, sys, random, itertools, tempfile, shlex
from pathlib import Path

def write(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(('id','date','amount','account','currency'))
        for k,v in rows: writer.writerow((k,'2025-03-01',v,'fair','USD'))

def run(bank,posts,out,*flags):
    c=[sys.executable,'-B','batch_balance.py',str(bank),str(posts),'--out',str(out),'--max-group','2',*flags]
    x=subprocess.run(c,capture_output=True,text=True)
    print('$',shlex.join(c),'exit',x.returncode,x.stdout.strip(),x.stderr.strip())
    return x.returncode

def opt(b,p):
    groups=[()] + [inds for size in (1,2) for inds in itertools.combinations(p,size)]
    valid=[[g for g in groups if not g or sum(p[j] for j in g)==target] for target in b.values()]
    allocations=[a for a in itertools.product(*valid) if len(set(itertools.chain.from_iterable(a)))==sum(map(len,a))]
    score=max(sum(map(bool,a)) for a in allocations)
    return score,[a for a in allocations if sum(map(bool,a))==score]

with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp); bank=t/'bank.csv'; posts=t/'posts.csv'
    rng=random.Random(780852)
    for i in range(35):
        b={f's{x}':rng.randrange(-3,7) for x in range(3)}
        p={f'p{x}':rng.randrange(-3,7) for x in range(5)}
        write(bank,b.items()); write(posts,p.items()); out=t/str(i)
        assert run(bank,posts,out)==0
        score,solutions=opt(b,p)
        report=json.loads((out/'review.json').read_text())
        got=[s['status'] for s in report['statements']]
        expected=[]
        for j in range(3):
            options={a[j] for a in solutions}
            expected.append('ambiguous' if len(options)>1 else 'unmatched' if options=={()} else 'forced')
        assert expected==got and score==report['matched_lower']==report['matched_upper'],(i,b,p,got,expected)
        actual=tuple(tuple(row['chosen_postings']) for row in report['statements'])
        assert actual in solutions
        for comp in report['components']:
            for alt in comp['alternatives']:
                whole=list(actual)
                for key,group in alt['allocation'].items(): whole[list(b).index(key)]=tuple(group)
                assert tuple(whole) in solutions and tuple(whole)!=actual
    print('35/35 CLI / powerset oracle trials passed; signed amounts, zero sums, forced, ambiguous, unmatched, full alternate witnesses checked.')
    write(bank,[('A',7),('B',3)]);write(posts,[('p',3),('q',4),('r',7)])
    assert run(bank,posts,t/'cap','--combination-budget','1')==3
    rr=json.loads((t/'cap'/'review.json').read_text());print('budget bounds',rr['matched_lower'],rr['matched_upper'],[s['status'] for s in rr['statements']])
    write(posts,[('twice',7),('twice',3)])
    assert run(bank,posts,t/'dup')==2 and not (t/'dup').exists()
    write(bank,[('A',25),('B',25)]); write(posts,[('-01',25),("'-01",25)])
    out=t/'ids'; assert run(bank,posts,out)==0
    with (out/'witnesses.csv').open() as f: print('witness sheet',list(csv.DictReader(f)))
    with (out/'witnesses.csv').open() as f: exported={r['posting_id'] for r in csv.DictReader(f)}
    print('distinct witness IDs:',sorted(exported))
    assert len(exported)==2, 'two separate posting IDs should be distinguishable on the CSV witness sheet'

"""Additional independent checks of the four frozen projects. Pass P01..P04 and project directory."""
import argparse
import csv
import itertools
import json
import os
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
import tempfile

def p01(src):
    data = json.loads((src/'evidence/sensitivity.json').read_text())['internal']
    n = len(data['p'])
    shapes = {}
    for order in itertools.permutations(range(n)):
        children = {key:[None,None] for key in order}
        root = order[0]
        for want in order[1:]:
            at = root
            while True:
                side = want > at
                if children[at][side] is None:
                    children[at][side] = want
                    break
                at = children[at][side]
        signature = root,tuple(tuple(children[k]) for k in range(n))
        if signature in shapes:
            continue
        depths = []
        for slot in range(2*n+1):
            at = root
            k = 0
            while at is not None:
                k += 1
                if slot == 2*at+1:
                    break
                at = children[at][slot > 2*at+1]
            depths.append(k)
        weights = [w for pair in zip(data['q'],data['p']) for w in pair] + data['q'][-1:]
        shapes[signature] = (sum(x*y for x,y in zip(depths,weights)),depths[2*data['gap']])
    for row in data['samples']:
        t = Fraction(row['t'])
        costs = [b+d*t for b,d in shapes.values()]
        best = min(costs)
        assert best == Fraction(row['cost']) and costs.count(best) == row['optimal_shapes']
        optimal_depths = sorted({d for b,d in shapes.values() if b+d*t == best})
        assert optimal_depths == row['optimal_depths']
    print('inserted permutations', 5040, 'distinct shapes',len(shapes),'all costs/tie counts/depths matched',len(data['samples']))
    for s in data['segments']:
        print('segment',s['after'],s['before'],'affine intercept/depth',s['base'],s['depth'])
    d='9'*4500
    payload='{"keys":["\\udc80"],"p":['+d+'],"q":[1,0]}'
    proc=subprocess.run([sys.executable,'-B',src/'obst.py','-'],input=payload.encode('ascii'),capture_output=True)
    assert proc.returncode==0
    result=json.loads(proc.stdout.decode('utf-8'),parse_int=str)
    assert result['weight']==result['weighted_comparisons']=='1'+'0'*4500
    assert result['tree']['nodes'][0]['key']==chr(0xdc80)
    print('combined surrogate plus carry: utf-8 output, exact 4501 decimal digits, U+DC80 preserved')

def p02(src):
    from mpmath import mp
    from ledger import Case,Grid
    from peak_phase import series
    mp.dps=100
    max_error=0
    for c in (2**-50,0.06673,0.27319,0.9819,1-2**-50):
        w=1e-12
        truth=mp.atan(mp.mpf(c)/mp.mpf(w))+mp.atan((1-mp.mpf(c))/mp.mpf(w))
        case=Case('peak',center=c,width=w)
        for split in (False,True):
            records=series(case,Grid(budget=4098,levels=12,tol=1e-8),split)
            for row in records:
                err=abs(mp.mpf(row['estimate'])-truth)
                assert row['error_lower']<=err<=row['error_upper']
                assert (err<=1e-8)==row['target']
                assert row['calls']<=4098
            if split:
                max_error=max(max_error,float(err))
            print('center',c,'split',split,'final calls',row['calls'],'reference error',float(err),'target',row['target'])
    print('independent 100-dps checks',len(records)*10,'split maximum observed absolute error',max_error)
    print('mpmath',mp.__class__.__module__)

def p03(src):
    import frechet
    rng=random.Random(33785)
    saved=0
    old=frechet.squared
    total=0
    for _ in range(120):
        a=[(rng.randrange(4),rng.randrange(2)) for _ in range(rng.randrange(2,11))]
        b=[(rng.randrange(4),rng.randrange(2)) for _ in range(rng.randrange(2,13))]
        for left,right in ((a,b),(b,a)):
            optimum=frechet.exact(left,right)
            for threshold in {max(0,optimum-1),optimum,optimum+1}:
                for flag in (False,True):
                    count=0
                    def tracked(p,q):
                        nonlocal count
                        count+=1
                        return old(p,q)
                    frechet.squared=tracked
                    try:
                        answer,cells,dead=frechet.decide(left,right,threshold,early_stop=flag)
                    finally:
                        frechet.squared=old
                    assert count==cells and answer==(optimum<=threshold)
                    if not flag:
                        assert cells==len(left)*len(right)
                    elif cells<len(left)*len(right):
                        saved+=1
                    total+=1
    print('kernel calls',total,'all measured distance calls equal returned cell counts; shortened invocations',saved)
    print('public paired study synthetic trajectory direction and cells are replayed independently in p03_check.py')

def p04(src):
    ids=['a'+chr(0xd800),'🌍',chr(0xdc80)+'z','e\u0301','é','a\x00b']
    edges=[{'id':eid,'u':i,'v':(i+1)%len(ids),'w':i-3} for i,eid in enumerate(ids)]
    graph={'n':len(ids),'edges':edges}
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        gf=temp/'g.json'
        cf=temp/'c.json'
        gf.write_bytes(json.dumps(graph,ensure_ascii=True).encode('ascii'))
        for enc in ('utf-8','utf-16','ascii:strict'):
            env={**os.environ,'PYTHONIOENCODING':enc}
            for method in ('global','scc'):
                result=subprocess.run([sys.executable,'-B',src/'solve.py',gf,'--stats','--potential-method',method],capture_output=True,env=env,check=True)
                cert=json.loads(result.stdout.decode('utf-8','strict'))
                stats=json.loads(result.stderr.decode('utf-8','strict'))
                assert set(cert['slack'])==set(ids)==set(cert['cycle']) and cert['mean']==[-1,2]
                cf.write_bytes(result.stdout)
                checked=subprocess.run([sys.executable,'-B',src/'verify.py',gf,cf],capture_output=True,env=env,check=True)
                verdict=json.loads(checked.stdout.decode('utf-8','strict'))
                assert verdict['valid'] and verdict['edges_checked']==len(ids)
                print('multi-ID exchange',enc,method,'mean',verdict['mean'],'edges',verdict['edges_checked'],'scans',stats['bf_scans'])
                bad=json.dumps(ids[2]);cf.write_text('{'+bad+':0,'+bad+':1}',encoding='ascii')
                rejected=subprocess.run([sys.executable,'-B',src/'verify.py',gf,cf],env=env,capture_output=True)
                assert rejected.returncode==1 and ids[2] in json.loads(rejected.stderr.decode('utf-8','strict'))['error']
    print('surrogate, emoji, NUL and distinct NFC/NFD identifiers shared one certificate; six success and six rejection runs')

if __name__=='__main__':
    tasks={'P01':p01,'P02':p02,'P03':p03,'P04':p04}
    parser=argparse.ArgumentParser()
    parser.add_argument('project',choices=tasks)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    src=args.directory.resolve()
    sys.path.insert(0,str(src))
    tasks[args.project](src)

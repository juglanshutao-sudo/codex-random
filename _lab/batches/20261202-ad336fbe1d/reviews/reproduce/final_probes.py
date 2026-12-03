"""Recheck revisions using independent inputs, oracle calculations and actual CLI byte streams."""
from fractions import Fraction as F
from itertools import permutations
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import mpmath as mp

root=Path(sys.argv[1])
for project in root.glob('*--ad33--p0[1-4]'):
    sys.path.insert(0,str(project))
from sensitivity import envelope
from ledger import Case, Grid
from peak_phase import series
from frechet import decide
from graph_io import graph_from_json
from solve import solve
from verify import check

def cli(project, script, args, env=None):
    return subprocess.run([sys.executable,'-B',str(next(root.glob('*--'+project))/script),*args],
                          capture_output=True, env=env)

def p01(tmp):
    # Enumerate concrete search trees by distinct insertion orders, preserving
    # each shape once for ties. Represent a search by a doubled target index.
    p=[4,9,6,3,6]; q=[7,10,7,6,3,5]; gap=3
    trees=set()
    for order in permutations(range(5)):
        tree={}
        for value in order:
            key=(None,True)
            while key in tree:
                parent=tree[key]
                key=parent,value>parent
            tree[key]=value
        depths=[]
        for t in range(-1,10):
            count=0; key=(None,True)
            while key in tree:
                pivot=tree[key]; count+=1
                if 2*pivot==t:break
                key=pivot,t>2*pivot
            depths.append(count)
        trees.add(tuple(depths))
    freq=[x for pair in zip(q,p) for x in pair]+q[-1:]
    env=envelope(p,q,gap,10); rows=[]
    for i in range(100):
        t=F(i,3)
        lower=min(sum(x*y for x,y in zip(d,freq))+t*d[2*gap] for d in trees)
        s=next(s for s in env['segments'] if F(s['after'])<=t and (s['before'] is None or t<F(s['before'])))
        assert F(s['base'])+s['depth']*t==lower
        rows.append({'t':str(t),'cost':str(lower)})
    h='9'*4300
    source=tmp/'tree.json';source.write_text('{"keys":["\\ud800"],"p":['+h+'],"q":['+h+',0]}')
    r=cli('p01','obst.py',[source]);d=json.loads(r.stdout.decode('utf8'),parse_int=str)
    assert r.returncode==0 and d['tree']['nodes'][0]['key']=='\ud800'
    assert d['weight']=='1'+'9'*4299+'8' and d['weighted_comparisons']==d['weight']
    assert d['dummy_visit_cost']=='2'+'9'*4299+'7' and d['mean']=='1'
    return dict(instances=rows,shapes=len(trees),segments=env['segments'],key_roundtrip=True,
                decimal_cost_digits=len(d['weighted_comparisons']),result_sha256=hashlib.sha256(r.stdout).hexdigest())

def p02():
    mp.mp.dps=110
    rows=[]
    for c in (2**-46,0.003717,0.37,0.999733,1-2**-46):
        for w in (1e-15,1e-10,0.43):
            case=Case('peak', center=c,width=w)
            cc,ww=mp.mpf(c),mp.mpf(w)
            true=mp.atan((1-cc)/ww)+mp.atan(cc/ww)
            ref=case.reference_bounds()
            mpf=lambda f: mp.mpf(f.numerator)/f.denominator
            assert mpf(ref.lower)<=true<=mpf(ref.upper)
            for split in (False,True):
                trials=series(case,Grid(levels=12,budget=4098,tol=1e-8),split)
                for r in trials:
                    err=abs(true-r['estimate'])
                    assert r['error_lower']<=err<=r['error_upper']
                    assert r['target']==(err<=1e-8)
                rows.append(dict(center=c,width=w,split=split,calls=r['calls'],abs_error=float(err),
                                 true=mp.nstr(true,44),levels=len(trials)))
    return rows

def p03(tmp):
    rows=[]
    for n,m in ((37,61),(61,37)):
        for k in (0,3,n//2,n-2,n-1):
            a=[(0,3 if i==k else 0) for i in range(n)]; b=[(0,0)]*m
            for aa,bb in ((a,b),(b,a)):
                fast=decide(aa,bb,0); full=decide(aa,bb,0,early_stop=False)
                assert not fast[0] and not full[0] and fast[2]==full[2]
                assert full[1]==n*m and (fast[2] is None or fast[1]==(1+fast[2])*len(bb))
                rows.append(dict(n=n,m=m,k=k,orientation='ab' if aa is a else 'ba',early=fast,full=full))
    coord='1'+'0'*2200; expected='1'+'0'*4400
    path=tmp/'points.json';path.write_text('{"a":[[0,0]],"b":[['+coord+',0]],"threshold_sq":'+expected+'}')
    cmd=cli('p03','leash.py',[path,'--certificate','--full-scan']);d=json.loads(cmd.stdout,parse_int=str)
    assert cmd.returncode==0 and d['reachable'] and d['exact_sq']==expected and d['certificate']['path']==[['0','0']]
    return dict(pruning=rows,digits=len(d['exact_sq']),cert_sha256=hashlib.sha256(cmd.stdout).hexdigest())

def p04(tmp):
    rng=random.Random(61779); stats=[]
    for _ in range(50):
        n=rng.randint(1,15)
        ee=[dict(u=rng.randrange(n),v=rng.randrange(n),w=rng.randrange(-27,27),id=str(i))
            for i in range(rng.randint(0,n*4))]
        g=graph_from_json(dict(n=n,edges=ee))
        a,sa=solve(g,'global');b,sb=solve(g,'scc')
        assert a==b and check(g,b)['valid']
        stats.append(dict(n=n,m=len(ee),status=a['status'],scan_scc=sb['bf_scans'],scan_global=sa['bf_scans']))
    h='9'*4800
    ids=['\ud801', '\udcff', '\x00🙂𝄞','\U0010ffff']
    outcomes=[]
    for s in ids:
        f=tmp/'graph.json';cert=tmp/'cert.json'
        labels=[json.dumps(s),json.dumps(s+'x')]
        f.write_text('{"n":1,"edges":[{"id":'+labels[0]+',"u":0,"v":0,"w":-'+h+'},{"id":'+labels[1]+',"u":0,"v":0,"w":'+h+'}]}')
        for encoding in ('utf-8','utf-16','ascii'):
            env={**os.environ,'PYTHONIOENCODING':encoding}
            r=cli('p04','solve.py',[f,'--stats'],env)
            assert r.returncode==0 and json.loads(r.stderr.decode('utf8'))['scc_count']==1
            d=json.loads(r.stdout.decode('utf8'),parse_int=str)
            assert d['cycle']==[s] and d['slack'][s+'x']=='1'+'9'*4799+'8'
            cert.write_bytes(r.stdout)
            checkr=cli('p04','verify.py',[f,cert],env);good=json.loads(checkr.stdout.decode('utf8'),parse_int=str)
            assert checkr.returncode==0 and good['valid'] and good['mean']==['-'+h,'1']
            cert.write_text('{'+labels[0]+':0,'+labels[0]+':1}')
            bad=cli('p04','verify.py',[f,cert],env)
            err=json.loads(bad.stderr.decode('utf8'))
            assert bad.returncode==1 and not err['valid'] and s in err['error']
            outcomes.append(dict(id=s,encoding=encoding,solve=r.returncode,verify=checkr.returncode,
                                 duplicate_error_code=bad.returncode,slack_digits=len(d['slack'][s+'x']),
                                 certificate_sha256=hashlib.sha256(r.stdout).hexdigest()))
    return dict(order_pairs=stats,combined_unicode_decimal=outcomes)

with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    output=dict(p01=p01(tmp),p02=p02(),p03=p03(tmp),p04=p04(tmp))
print(json.dumps(output,ensure_ascii=True,indent=2))

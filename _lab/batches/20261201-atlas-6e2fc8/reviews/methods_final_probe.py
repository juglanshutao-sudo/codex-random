"""Independent V2/V3 methods checks for batch 20261201-atlas-6e2fc8."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, combinations_with_replacement, product
import json
from math import ceil, comb, fsum, gcd, prod
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
def project(slot):
    return next(ROOT.glob(f'*--6e2fc8--p{slot:02d}'))


def p01():
    folder = project(1)
    saved = json.loads((folder/'results/v3-shift.json').read_text())['shift']
    # The tail of the two-sided stopping time is exactly c or fewer bad items
    # AND fewer than n-c good items at draw t. Difference adjacent tail masses.
    def tail(t, bad):
        return sum((F(comb(bad, j)*comb(40-bad, t-j),comb(40, t))
                    for j in range(max(0, t-12, t+bad-40), min(t,bad,2)+1)),F())
    marginals = [[(i,tail(i-1,d)-tail(i,d)) for i in range(1,16)] for d in (2,6,12)]
    full = Counter()
    for terms in product(*marginals):
        full[sum(i for i,_ in terms)] += prod(w for _,w in terms)
    assert {str(i):str(w) for i,w in full.items() if w} == saved['pmf']
    assert sum(w for i,w in full.items() if i>40) == F(saved['p_exceeds_budget'])
    assert sum(i*w for i,w in full.items()) == F(saved['mean_inspected'])
    assert all(min(i for i in range(46) if sum(w for j,w in full.items() if j<=i)>=F(k,100)) == saved['quantiles'][str(k)] for k in (50,90,95,99))
    ring = json.loads((folder/'results/v2-order.json').read_text())
    seq = ring['ordered_ring']*2
    t = [(min(next((j+1 for j in range(5) if s[:j+1].count('0')>=4 or s[:j+1].count('1')>=2),5),5),
          s.count('1')<=1) for s in (seq[i:i+5] for i in range(12))]
    assert F(sum(a for _,a in t),len(t)) == F(ring['rotating_start']['p_accept'])
    assert F(sum(j for j,_ in t),len(t)) == F(ring['rotating_start']['mean_inspected'])
    print('P01',len(saved['pmf']), 'positive mass totals, P(T>40)', saved['p_exceeds_budget'],'ring start cases',len(t))


def p02():
    folder = project(2)
    sys.path.insert(0,str(folder))
    from model import fit
    rng = random.Random(811)
    checks = 0
    for _ in range(140):
        caps = [rng.randrange(13) for _ in range(rng.randrange(4,18))]
        rows = [(min(c,rng.randrange(15)),c) for c in caps]
        for level in (F(1,10),F(1,2),F(4,5),F(19,20)):
            k = ceil(level*len(rows))
            bounds = fit(rows,level)['sample_quantile_bounds']
            for value in (*range(16),10000):
                # Construct the closest feasible demand to the candidate on
                # every day. This simultaneously minimizes below/above counts.
                world = [s if s<c else max(s,value) for s,c in rows]
                attainable = sorted(world)[k-1] == value
                claim = bounds['lower']<=value and (bounds['upper'] is None or value<=bounds['upper'])
                assert attainable == claim
                checks += 1
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        def run(i):
            return subprocess.run([sys.executable,'-B',str(folder/'stockout.py'),'study','--out',str(out),'--seeds','2','--seed-start',str(i),
                                   '--train','9','--test','11','--regimes','mixed'],capture_output=True,text=True)
        (out/'trials.csv').write_bytes(b'prior trial data\n')
        (out/'summary.csv').mkdir()
        assert run(0).returncode and (out/'trials.csv').read_bytes()==b'prior trial data\n'
        (out/'trials.csv').unlink()
        (out/'summary.csv').rmdir()
        with ThreadPoolExecutor(max_workers=5) as pool:
            published = list(pool.map(run,[73,81,81,94,100]))
        for proc,seed in zip(published,[73,81,81,94,100]):
            assert not proc.returncode, proc.stderr
            snapshot = Path(proc.stdout.strip().split()[-1])
            raw = (snapshot/'run.json').read_bytes()
            m = json.loads(raw)
            assert sha256(raw).hexdigest()==snapshot.name
            assert all(sha256((snapshot/n).read_bytes()).hexdigest()==h for n,h in m['sha256'].items())
            rows = list(csv.DictReader((snapshot/'trials.csv').open()))
            assert [int(r['seed']) for r in rows]==[seed,seed+1]
            summary = list(csv.DictReader((snapshot/'summary.csv').open()))
            assert len(summary)==1 and int(summary[0]['seeds'])==2 and m['config']['seed_start']==seed
        assert len({proc.stdout for proc in published})==4
    print('P02',checks,'feasibility queries, original publication failure, 5 overlapping publishers, 4 immutable bundles')


def p04():
    folder = project(4)
    expected = json.loads((folder/'evidence/v3-tie-atlas.json').read_text())
    examples = expected['first_strict_tightening']
    def legal(p,h):
        fs,rs = zip(*(divmod(h*v,sum(p)) for v in p))
        slots = h-sum(fs)
        if not slots:
            return [fs]
        cutoff = sorted(rs,reverse=True)[slots-1]
        fixed = {i for i,r in enumerate(rs) if r>cutoff}
        tied = [i for i,r in enumerate(rs) if r==cutoff]
        return [tuple(x+(i in fixed or i in selected) for i,x in enumerate(fs))
                for selected in combinations(tied,slots-len(fixed))]
    def loss(a,b):
        return int(any(i>j for i,j in zip(a,b)))
    def band(p):
        return 'low' if p[-1]<=2*p[0] else 'high' if p[-1]>=4*p[0] else 'middle'
    totals = defaultdict(Counter)
    sliced = defaultdict(Counter)
    for k in (3,4):
        for p in combinations_with_replacement(range(1,31),k):
            if sum(p)>32 or gcd(*p)>1:
                continue
            # Bit j represents existence of a path with exactly j losses.
            state = dict.fromkeys(legal(p,1),1)
            outer_lo = outer_hi = 0
            for h in range(2,32):
                choices = legal(p,h)
                nxt = dict.fromkeys(choices,0)
                costs = set()
                for a,b in product(state,choices):
                    c = loss(a,b)
                    costs.add(c)
                    nxt[b] |= state[a]<<c
                if h==7 and sum(p)==13 and k==3:
                    row = sliced[band(p)]
                    row['pairs']+=1
                    if len(state)==len(nxt)==1:
                        row['eligible']+=1
                        row['losses']+=min(costs)
                outer_lo += min(costs)
                outer_hi += max(costs)
                state = nxt
            bits = 0
            for v in state.values():
                bits |= v
            lo = (bits&-bits).bit_length()-1
            hi = bits.bit_length()-1
            totals[band(p)].update(vectors=1,steps=30,attainable_low=lo,attainable_high=hi,
                                   outer_low=outer_lo,outer_high=outer_hi,tighter_vectors=int(lo>outer_lo or hi<outer_hi))
    assert totals==expected['bands']
    slice_expected=json.loads((folder/'evidence/v2-slice.json').read_text())
    assert all(all(sliced[b][key]==v for key,v in vals.items()) for b,vals in slice_expected.items())
    for path,cost in zip(examples['witnesses'],examples['attainable']):
        assert all(tuple(v) in legal(examples['population'],h) for h,v in enumerate(path,1))
        assert sum(loss(a,b) for a,b in zip(path,path[1:])) == cost
    print('P04',sum(row['vectors'] for row in totals.values()),'bit-set traversals; slice',slice_expected,'witnesses',examples['attainable'])


def p03():
    folder = project(3)
    sys.path.insert(0,str(folder))
    from interpolation import make_basis, nodes
    xs = nodes('uniform',49)
    q = -.99
    def fh_value(signs):
        with localcontext() as ctx:
            ctx.prec=105
            x = [Decimal.from_float(v) for v in xs]
            y = [Decimal(v) for v in signs]
            point = Decimal.from_float(q)
            values,weights = [],[]
            for i in range(3):
                # Direct Neville interpolation on each of three local
                # 47-knot windows, with signed FH blending at the query.
                xx=x[i:i+47]
                cur=y[i:i+47]
                for step in range(1,47):
                    cur=[((point-xx[j])*cur[j+1]-(point-xx[j+step])*cur[j])/(xx[j+step]-xx[j]) for j in range(len(cur)-1)]
                weights.append(Decimal((-1)**i)/prod(point-z for z in xx))
                values.append(cur[0])
            return sum(a*b for a,b in zip(weights,values))/sum(weights)
    gaps=[]
    for mode in ('binary64','auto'):
        row=make_basis(xs,'fh',46,precision=mode)(q)
        ref=fh_value([1 if w>=0 else -1 for w in row])
        gaps.append(abs(Decimal.from_float(fsum(map(abs,row)))/ref-1))
    assert gaps[0]>Decimal('1e-5') and gaps[1]<Decimal('1e-14')
    meshes=[]
    with TemporaryDirectory() as tmp:
        for size,parts in [(33,1),(33,4),(1001,1),(1001,2)]:
            out=Path(tmp)/f'g{size}-{parts}'
            cmd=[sys.executable,'-B',str(folder/'runge_scope.py'),'--nodes','33','--layouts','uniform',
                 '--functions','runge','hidden_peak','--grid',str(size),'--edge-subdivisions',str(parts),'--seeds','41','--out',str(out)]
            proc=subprocess.run(cmd,capture_output=True,text=True,check=True)
            import gzip
            grouped=defaultdict(list)
            with gzip.open(out/'profiles.csv.gz','rt') as stream:
                for r in csv.DictReader(stream):
                    grouped[r['method'],r['function']].append((float(r['x']),abs(float(r['estimate'])-float(r['truth']))))
            with (out/'clean.csv').open() as stream:
                for r in csv.DictReader(stream):
                    vals=grouped[r['method'],r['function']]
                    for reg,select in [('edge',lambda x:abs(x)>=.8),('inner',lambda x:abs(x)<.8),('global',lambda x:True)]:
                        value,negx=max((e,-x) for x,e in vals if select(x))
                        assert (value,-negx)==(float(r[f'{reg}_max']),float(r[f'{reg}_x']))
            base={float(F(2*i-(size-1),size-1)) for i in range(size)}
            finest=(size-1)*parts
            actual=base | ({-.8,.8} | {float(F(j*2-finest,finest)) for j in range(finest+1) if 5*abs(2*j-finest)>=4*finest} if parts>1 else set())
            edge={x for x in actual if abs(x)>=.8}
            off=edge-set(nodes('uniform',33))
            coverage=next(csv.DictReader((out/'coverage.csv').open()))
            assert set(x for x,_ in next(iter(grouped.values())))==actual
            assert int(coverage['edge_off_node'])==len(off)
            assert ('edge grid only tests sample nodes' in proc.stderr) == (not off)
            refs=list(csv.DictReader((out/'refinement.csv').open()))
            for r in refs:
                pairs=grouped[r['method'],r['function']]
                assert (float(r['base_edge_max']),-float(r['base_x'])) == max((y,-x) for x,y in pairs if x in base&edge)
                assert (float(r['used_edge_max']),-float(r['used_x'])) == max((y,-x) for x,y in pairs if x in edge)
            peak=next(r for r in refs if r['method']=='linear' and r['function']=='hidden_peak')
            meshes.append((size,parts,len(actual),len(off),float(peak['used_edge_max'])))
    assert meshes[2][-1]<1e-10 and meshes[3][-1]>.999999
    print('P03 witness relative errors',*[format(g,'.4g') for g in gaps],'grid, subdivision, total, edge-off-node, hidden peak',meshes)


if __name__=='__main__':
    for name in sys.argv[1:] or ['p01','p02','p03','p04']:
        {'p01':p01,'p02':p02,'p03':p03,'p04':p04}[name]()

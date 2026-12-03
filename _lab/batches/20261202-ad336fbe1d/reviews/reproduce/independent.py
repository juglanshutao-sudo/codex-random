"""Run from anywhere: python -B independent.py /path/to/clean/parent p01|p02|p03|p04."""
import collections
import itertools
import json
import math
import platform
import random
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

root, slot = Path(sys.argv[1]), sys.argv[2]
project = next(root.glob('*--ad33--' + slot))
sys.path.insert(0, str(project))
rng = random.Random(202612021114)


def command(files, args):
    with tempfile.TemporaryDirectory() as tmp:
        for name, obj in files.items():
            (Path(tmp)/name).write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(project/args[0]), *args[1:]],
                                cwd=tmp, capture_output=True, text=True)
    # Compress only very large successful JSON in the report.
    out = result.stdout
    return dict(args=args, code=result.returncode, out=out if len(out) < 600 else f"{len(out)} characters",
                error=result.stderr.splitlines()[-1:])


def p01():
    from obst import solve

    def make_profile(order):
        # Insert each key into an ordinary BST; then follow real searches for exact
        # keys and for interleaved half-integer probes that represent misses.
        links = {}
        for k in order:
            node = None
            side = True
            while (node, side) in links:
                node = links[node, side]
                side = k > node
            links[node, side] = k
        depths = []
        for twice in range(-1, 2*len(order)):
            depth, node, side = 0, None, True
            while (node, side) in links:
                node = links[node, side]
                depth += 1
                if 2*node == twice:
                    break
                side = twice > 2*node
            depths.append(depth)
        return (order[0], tuple(depths))

    cases = []
    for n in (2, 4, 6):
        profiles = set(make_profile(o) for o in itertools.permutations(range(n)))
        for i in range(25):
            freq = [rng.choice([0, 0, 1, 10, 101]) for _ in range(2*n+1)]
            if i == 0:
                freq = [0]*(2*n+1)
            if i == 1:
                freq[n+1] += 10**120
            oracle = min((sum(x*y for x,y in zip(depths, freq)), k) for k,depths in profiles)
            r = solve(dict(keys=list(range(n)), p=freq[1::2], q=freq[::2]))
            got = (r['weighted_comparisons'], r['roots_by_start'][0][-1])
            assert got == oracle
            cases.append(dict(n=n, freq=freq, permutation_profiles=len(profiles), root=got[1], cost=got[0]))
    b = '9'*4300
    source = '{"keys":[0],"p":['+b+'],"q":['+b+',0]}'
    return dict(oracle=cases, boundary=command({'g.json':source}, ['obst.py','g.json']))


def p02():
    import mpmath as mp
    from ledger import Case, Grid, experiment, node
    mp.mp.dps = 90
    rows=[]
    for gaps in (1, 8, 64):
        for side in ('left','right'):
            c = 2**-53*gaps if side=='left' else 1-2**-53*gaps
            for w in (1e-15, 1e-14):
                case=Case('peak',center=c,width=w)
                grid=Grid(levels=12,budget=16385)
                row=experiment(case,grid)['rows'][-1]
                m=row['half_intervals']
                # Avoid forming a coordinate near 1; compare in the local chart.
                def cb(k):
                    x,d,weight=node(grid.cutoff*k/m)
                    dx=(1-c)-d if k>=0 else d-c
                    return weight*w/(dx*dx+w*w)
                stable=grid.cutoff/m*math.fsum(cb(k)*(.5 if abs(k)==m else 1)
                                                 for k in range(-m,m+1))
                cc, ww = mp.mpf(c), mp.mpf(w)
                # Independent integral in z=(x-c)/w with z=tan(theta).
                ref=mp.atan((1-cc)/ww)-mp.atan(-cc/ww)
                rows.append(dict(side=side,ulps=gaps,width=w,calls=row['calls'],center=c,
                                 actual=row['estimate'],local=stable,ref=mp.nstr(ref,36),
                                 abs_error=float(abs(ref-row['estimate'])),
                                 local_error=float(abs(ref-stable))))
    return dict(mpmath=mp.__version__,endpoint_peaks=rows)


def p03():
    import frechet
    rows=[]
    for n,m in ((1,7),(4,9),(9,4),(9,9)):
        for rep in range(32):
            a=[(rng.randrange(-7,8),rng.randrange(-7,8)) for _ in range(n)]
            b=[(rng.randrange(-7,8),rng.randrange(-7,8)) for _ in range(m)]
            ds={(i,j):sum((p-q)**2 for p,q in zip(x,y)) for i,x in enumerate(a) for j,y in enumerate(b)}
            # Threshold-connectivity oracle: retain all cells below a level and
            # perform a graph flood forward from the single start.
            def connected(threshold):
                pool={k for k,d in ds.items() if d<=threshold}
                if (0,0) not in pool:
                    return False
                queue=collections.deque([(0,0)])
                pool.remove((0,0))
                while queue:
                    i,j=queue.popleft()
                    if (i,j)==(n-1,m-1):
                        return True
                    for k in ((i+1,j),(i,j+1),(i+1,j+1)):
                        if k in pool:
                            queue.append(k)
                            pool.remove(k)
                return False
            best=next(t for t in sorted(set(ds.values())) if connected(t))
            assert best==frechet.exact(a,b)
            reverse=frechet.exact(a[::-1],b[::-1])
            path=frechet.certificate(a,b,best)
            assert reverse==best and path[0]==(0,0) and path[-1]==(n-1,m-1)
            assert all((x-i,y-j) in [(0,1),(1,0),(1,1)] for (i,j),(x,y) in zip(path,path[1:]))
            assert max(ds[k] for k in path)==best
            for t in (max(0,best-1),best,best+1):
                assert frechet.decide(a,b,t)[0]==connected(t)
            rows.append(dict(n=n,m=m,rep=rep,optimum=best,greedy=max(ds[k] for k in frechet.greedy(a,b))))
    s='{"a":[[0,0]],"b":[[1'+'0'*2200+',0]],"threshold_sq":0}'
    return dict(oracle=rows,boundary=command({'g.json':s},['leash.py','g.json','--certificate']))


def p04():
    from graph_io import graph_from_json
    from solve import solve
    from verify import check
    rows=[]
    for n in (1, 2, 4, 8):
        for rep in range(40):
            edges=[dict(u=rng.randrange(n),v=rng.randrange(n),id=str(j),w=rng.randrange(-19,20))
                   for j in range(rng.randrange(3*n+1))]
            # Any globally cheapest mean is attained on a simple cycle of length
            # <= n. Compute least total of a closed walk of each such length
            # from EVERY possible start, then minimize the exact fractions.
            candidates=[]
            for start in range(n):
                d={start:0}
                for length in range(1,n+1):
                    new={}
                    for e in edges:
                        u,v,w=e['u'],e['v'],e['w']
                        if u in d and (v not in new or d[u]+w<new[v]):
                            new[v]=d[u]+w
                    d=new
                    if start in d:
                        candidates.append(Fraction(d[start],length))
            ref=min(candidates,default=None)
            offsets=[rng.randrange(-10**25,10**25) for _ in range(n)]
            for change in (False,True):
                # Relabel vertices in reverse order; add a telescoping difference
                # to weights; reverse edge presentation. All cycle means persist.
                ee=[dict(u=n-1-e['u'],v=n-1-e['v'],w=e['w']+offsets[e['u']]-offsets[e['v']],id=e['id'])
                    for e in reversed(edges)] if change else edges
                g=graph_from_json({'n':n,'edges':ee})
                cert,_=solve(g)
                got=Fraction(*cert['mean']) if cert['status']=='optimal' else None
                assert got==ref and check(g,cert)['valid']
            rows.append(dict(n=n,rep=rep,m=len(edges),mean=str(ref)))
    b='9'*4300
    s='{"n":1,"edges":[{"u":0,"v":0,"id":"a","w":-'+b+'},{"u":0,"v":0,"id":"b","w":'+b+'}]}'
    return dict(oracle=rows,boundary=command({'g.json':s},['solve.py','g.json']))


if __name__=='__main__':
    result={'project':project.name,'python':sys.version,'platform':platform.platform(),'seed':202612021114}
    result.update({'p01':p01,'p02':p02,'p03':p03,'p04':p04}[slot]())
    print(json.dumps(result,indent=2,ensure_ascii=False))

"""Run the finite-grid comparison or query a single input mode."""
import argparse
import csv
from pathlib import Path
import numpy as np
from axis import Grid, Relax, METHODS, mode, norm, signed_symbol, exact_high


def cases(n):
    for stretch in (1,4,8):
        yield f"mesh-{stretch}", Grid(n,stretch)
    for angle in (0,22.5,45,90):
        yield f"tensor-{angle:g}", Grid(n,1,64,angle)


def write_csv(out, name, rows):
    with (out/name).open("w",newline="") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0])
        wr.writeheader()
        wr.writerows(rows)


def mode_grid(n):
    return sorted({1, 2, (n+1)//4,(n+1)//2,3*(n+1)//4,n-1,n})


def probe(solver, p, q):
    u = mode(solver.grid.n,p,q)
    new = solver.step(u)
    gain = norm(new)/norm(u)
    projection = np.sum(u*new) / np.sum(u*u)
    leakage = norm(new-projection*u)/norm(u)
    return gain, leakage


def study(out, sizes=(15,31,63), target=.1, limit=4096):
    out.mkdir(exist_ok=True,parents=True)
    probes, summaries, curves = [], [], []
    for n in sizes:
        for name,g in cases(n):
            for method in METHODS:
                s=Relax(g,method)
                observed_high = 0.
                for p in mode_grid(n):
                    for q in mode_grid(n):
                        gain,leak = probe(s,p,q)
                        analytic = "" if s.cross else abs(float(signed_symbol(g,method,p,q)))
                        probes.append(dict(n=n,case=name,method=method,p=p,q=q,gain=gain,
                                           orthogonal_leakage=leak,analytic_gain=analytic))
                        if max(p,q)*2 >= n+1:
                            observed_high=max(observed_high,gain)
                # Fixed mixture contains both stripe orientations and the slowest sine.
                u=sum(mode(n,p,q) for p,q in ((1,1),(1,n),(n,1),
                      ((n+1)//4,3*(n+1)//4),(3*(n+1)//4,(n+1)//4),(n,n)))
                initial = norm(u)
                setup,cost=s.work()
                checkpoints={0,1,2,4,8,16,32,64,128,256,512,1024,2048,limit}
                for k in range(limit+1):
                    rel=norm(u)/initial
                    if k in checkpoints or rel <= target:
                        curves.append(dict(n=n,case=name,method=method,sweep=k,error_ratio=rel,
                                           arithmetic=setup+k*cost))
                    if rel<=target or k==limit:
                        break
                    u=s.step(u)
                exact,px,qy = ("","","") if s.cross else exact_high(g, method)
                summaries.append(dict(n=n,case=name,stretch=g.stretch,contrast=g.contrast,
                    angle=g.angle,method=method,sampled_high=observed_high,exact_high=exact,
                    worst_p=px,worst_q=qy,target=target,hit=int(rel<=target),sweeps=k,
                    error_ratio=rel,setup=setup,per_sweep=cost,arithmetic=setup+k*cost))
    for name,rows in (("probes.csv",probes),("summary.csv",summaries),("traces.csv",curves)):
        write_csv(out,name,rows)
    return summaries


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(required=True,dest="command")
    p=sub.add_parser("probe",help="one real-grid update per method")
    p.add_argument("--n",type=int,default=31)
    p.add_argument("--stretch",type=float,default=8)
    p.add_argument("--contrast",type=float,default=1)
    p.add_argument("--angle",type=float,default=0)
    p.add_argument("--p",type=int,default=1)
    p.add_argument("--q",type=int)
    p.add_argument("--omega",type=float,default=2/3)
    b=sub.add_parser("batch",help="write benchmark CSVs")
    b.add_argument("--out",type=Path,default=Path("evidence"))
    b.add_argument("--sizes",type=int,nargs="+",default=[15,31,63])
    b.add_argument("--limit",type=int,default=4096)
    b.add_argument("--target",type=float,default=.1)
    args=ap.parse_args()
    try:
        if args.command=="probe":
            g=Grid(args.n,args.stretch,args.contrast,args.angle)
            for m in METHODS:
                s=Relax(g,m,args.omega)
                gain,leak=probe(s,args.p,args.n if args.q is None else args.q)
                setup,cost=s.work()
                print(f"{m:7} gain={gain:.8f} leakage={leak:.8f} setup={setup} sweep={cost}")
        else:
            if not 0 < args.target < 1 or not 1 <= args.limit <= 100000:
                raise ValueError("target must be in (0,1), limit in [1,100000]")
            for n in args.sizes:
                Grid(n)
                if n<7:
                    raise ValueError("batch needs n >= 7 for distinct mixed modes")
            rows=study(args.out,args.sizes,args.target,args.limit)
            print(f"wrote {len(rows)} case/method rows to {args.out}")
    except ValueError as ex:
        ap.error(str(ex))


if __name__=="__main__":
    main()

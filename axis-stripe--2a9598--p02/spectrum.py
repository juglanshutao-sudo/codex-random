"""All-frequency asymptotic convergence of finite-grid weighted block Jacobi."""
import argparse
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import eigsh
from axis import Grid, Relax, METHODS, norm
from study import cases, write_csv


def matrices(grid, method):
    n = grid.n
    a, b, c = grid.weights
    y, x = np.indices((n,n))
    offsets = [(0,0,2*(a+b)), (0,-1,-a), (0,1,-a), (-1,0,-b), (1,0,-b)]
    if c:
        offsets += [(-1,-1,-c), (1,1,-c), (-1,1,c), (1,-1,c)]
    rows, cols, values, block = [], [], [], []
    for dy, dx, coefficient in offsets:
        yy, xx = y+dy, x+dx
        use = (xx>=0) & (xx<n) & (yy>=0) & (yy<n)
        row = (y[use]*n + x[use])
        rows.extend(row)
        cols.extend(yy[use]*n + xx[use])
        values.extend(np.full(row.size,coefficient))
        in_block = (dx==0 and dy==0) or (method=="line-x" and dy==0) or (method=="line-y" and dx==0)
        block.extend(np.full(row.size,coefficient if in_block else 0.0))
    shape=(n*n,n*n)
    A=coo_matrix((values,(rows,cols)),shape=shape).tocsc()
    M=coo_matrix((block,(rows,cols)),shape=shape).tocsc()
    M.eliminate_zeros()
    return A,M


def measure(grid, method, omega=2/3):
    A,M = matrices(grid,method)
    # A and M are SPD, so the two spectral endpoints suffice even if T is nonsymmetric.
    # A broad deterministic start avoids symmetry-invariant starting vectors.
    start = np.random.default_rng(927).normal(size=A.shape[0])
    kwargs=dict(k=1,M=M,v0=start,tol=2e-12)
    lo, left=eigsh(A,sigma=0.0,which="LM",**kwargs)
    hi, right=eigsh(A,which="LA",**kwargs)
    lam_lo, lam_hi=float(lo[0]),float(hi[0])
    residuals=[]
    for lam,v in ((lam_lo,left[:,0]),(lam_hi,right[:,0])):
        av=A@v
        mv=M@v
        residuals.append(norm(av-lam*mv)/(norm(av)+lam*norm(mv)))
    mu_lo,mu_hi = 1-omega*lam_hi,1-omega*lam_lo
    mu,vec=(mu_hi,left) if abs(mu_hi)>=abs(mu_lo) else (mu_lo,right)
    field=vec[:,0].reshape(grid.n,grid.n)
    # Apply the production propagator to the calculated extremal eigenvector.
    after=Relax(grid,method,omega).step(field)
    return dict(lambda_min=lam_lo,lambda_max=lam_hi,mu_min=mu_lo,mu_max=mu_hi,
                spectral_radius=abs(mu),max_relative_eigen_residual=max(residuals),
                replay_ratio=norm(after)/norm(field),replay_defect=norm(after-mu*field)/norm(field))


def run(out,sizes):
    rows=[]
    for n in sizes:
        if not 3<=n<=63:
            raise ValueError("spectral batch supports n in [3,63]")
        for name,g in cases(n):
            for method in METHODS:
                rows.append(dict(n=n,case=name,method=method,**measure(g,method)))
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out,"spectrum.csv",rows)
    print(f"wrote {len(rows)} spectral endpoint comparisons to {out}")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,default=Path("evidence"))
    ap.add_argument("--sizes",type=int,nargs="+",default=[7,15,31,63])
    run(**vars(ap.parse_args()))

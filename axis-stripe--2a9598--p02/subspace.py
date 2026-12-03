"""Exhaustive finite-grid singular-value audit of high-frequency inputs."""
import argparse
from pathlib import Path
import numpy as np
from scipy.linalg import svd
from axis import Grid, Relax, METHODS, mode, norm
from study import write_csv


def high_basis(n):
    pairs=[(p,q) for p in range(1,n+1) for q in range(1,n+1)
           if 2*max(p,q)>=n+1]
    return np.stack([mode(n,p,q) for p,q in pairs])


def analyze(solver,basis):
    # Each column of TQ is a measured update; Q contains orthonormal columns.
    n=solver.grid.n
    columns=solver.step(basis).reshape(len(basis),n*n).T
    left,sv,right=svd(columns,full_matrices=False,check_finite=False,lapack_driver="gesdd")
    coef=right[0].copy()
    # Reproducible sign for the saved extremizer.
    if coef[np.argmax(abs(coef))]<0:
        coef *= -1
    initial=(coef @ basis.reshape(len(basis),-1)).reshape(n,n)
    output=solver.step(initial)
    projected=(basis.reshape(len(basis),-1) @ output.ravel()) @ basis.reshape(len(basis),-1)
    low=norm(output.ravel()-projected)
    residual=norm(columns.T@(columns@coef)-sv[0]**2*coef)
    return dict(high_dimension=len(basis),single_mode_max=float(np.linalg.norm(columns,axis=0).max()),
                subspace_norm=float(sv[0]),replay_gain=norm(output)/norm(initial),
                normal_residual=residual,low_output_norm=low),initial,output


def run(out,sizes):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n in sizes:
        if not 5 <= n <= 31:
            raise ValueError("dense SVD audit supports 5–31 interior points per axis")
        basis=high_basis(n)
        for angle in (0,11.25,22.5,33.75,45,56.25,67.5,78.75,90):
            for method in METHODS:
                info,initial,result=analyze(Relax(Grid(n,1,64,angle),method),basis)
                rows.append(dict(n=n,angle=angle,method=method,**info))
                if n==31 and angle==45 and method=="line-x":
                    np.savez_compressed(out/"worst-mix.npz",initial=initial,after=result)
    write_csv(out,"subspace.csv",rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,default=Path("evidence"))
    ap.add_argument("--sizes",type=int,nargs="+",default=[15,31])
    run(**vars(ap.parse_args()))

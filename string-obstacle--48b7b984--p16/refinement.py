"""Paired meshes for a fixed physical obstacle with exact continuous equilibrium."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path

from string_lab import Case, solve

LEFT=Q(1,4)
RIGHT=Q(3,4)


def continuous(x):
    distance=max(Q(0),LEFT-x,x-RIGHT)
    return distance**2/2


def max_profile_error(x,u):
    largest=Q(0)
    for lo,hi,v,w in zip(x,x[1:],u,u[1:]):
        slope=(w-v)/(hi-lo)
        # On the outer parabolas the derivative of exact u is x-LEFT or x-RIGHT.
        candidates=[lo,hi]
        for edge in (LEFT,RIGHT):
            if lo<=edge<=hi:
                candidates.append(edge)
        for stationary,valid in ((LEFT+slope, slope<=0),(RIGHT+slope,slope>=0)):
            if valid and lo<=stationary<=hi:
                candidates.append(stationary)
        largest=max(largest,*(abs(v+slope*(s-lo)-continuous(s)) for s in candidates))
    return largest


def write(path,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    out=parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    nodes=[]
    metrics=[]
    for n in (8,9,16,17,32,33,64,65):
        dx=Q(1,n)
        x=[i*dx for i in range(n+1)]
        c=Case((Q(1,32),Q(1,32)),(1/dx,)*n,(dx,)*(n-1),(Q(0),)*(n-1))
        eq=solve(c)["envelope"]
        if not eq["kkt"]:
            raise ArithmeticError(f"uncertified equilibrium at N={n}")
        u=eq["u"]
        supported=[x[i] for i in range(1,n) if eq["r"][i-1]>0]
        nodal=max(abs(v-continuous(s)) for s,v in zip(x,u))
        for i,(s,v) in enumerate(zip(x,u)):
            nodes.append(dict(N=n,node=i,x=s,u=v,continuous_u=continuous(s),
                              error=v-continuous(s),reaction=eq["r"][i-1] if 0<i<n else "",
                              state=eq["state"][i-1] if 0<i<n else "fixed"))
        total=sum(eq["r"])
        metrics.append(dict(N=n,dx=dx,aligned=(n%4==0),left_support=supported[0],right_support=supported[-1],
                            support_error=max(abs(LEFT-supported[0]),abs(RIGHT-supported[-1])),
                            nodal_max_error=nodal,profile_max_error=max_profile_error(x,u),
                            sum_reaction=total,reaction_error=abs(Q(1,2)-total),kkt=eq["kkt"]))
    write(out/"mesh_nodes.csv",nodes)
    write(out/"mesh_metrics.csv",metrics)


if __name__=="__main__":
    main()

"""Additional matched-precision contour trial and independent diffusion oracle."""
import argparse
import csv
from functools import cache
from pathlib import Path

import mpmath as m

from study import transform

BUDGETS = (16, 32, 64, 128)
POSITIVES = (".001", ".1", "1", "3.16227766", "6")
DIGITS = 200


@cache
def reference(family, offset):
    with m.workdps(230):
        u=m.mpf(offset)
        if u<=0:
            return m.mpf(0)
        if family=="decay":
            return m.exp(-u)
        if family=="ring":
            return m.sin(12*u)*m.exp(-u/2)
        # Gaussian tail integral, shifted to avoid sampling only the exponentially
        # small far tail. It uses neither erfc nor an inverse-Laplace routine.
        x=1/(2*m.sqrt(u))
        integral=m.quad(lambda v:m.exp(-v*v-2*x*v), [0,1,m.inf])
        return 2*m.exp(-x*x)*integral/m.sqrt(m.pi)


def fixed(t, budget, evaluate):
    r=m.mpf(2)*budget/5
    terms=[m.exp(r)*evaluate(r/t)/2]
    for k in range(1,budget):
        theta=m.pi*k/budget
        cot=m.cot(theta)
        z=r*theta*(cot+1j)
        w=1+1j*(theta*(1+cot*cot)-cot)
        terms.append(m.exp(z)*w*evaluate(z/t))
    return 2*m.fsum(terms).real/(5*t)


def modified(t, budget, evaluate):
    # Eq. (15) in Dingfelder & Weideman. The 2B full midpoint nodes
    # consist of B conjugate pairs for a real time-domain signal.
    total=2*budget
    sigma,mu,alpha,nu=map(m.mpf,(".6122",".5017",".6407",".2645"))
    terms=[]
    for k in range(budget):
        theta=(2*k+1)*m.pi/total
        cot=m.cot(alpha*theta)
        z=total*(-sigma+mu*theta*cot+1j*nu*theta)
        derivative=total*(mu*(cot-alpha*theta*(1+cot*cot))+1j*nu)
        terms.append(m.exp(z)*evaluate(z/t)*derivative)
    return 2*m.fsum(terms).imag/(total*t)


def experiment():
    with m.workdps(DIGITS):
        for family in ("decay","ring","diffusion"):
            for delay in ("0","4"):
                for offset in (("-.1",) if delay=="4" else ()) + POSITIVES:
                    u,a=m.mpf(offset),m.mpf(delay)
                    truth=reference(family,offset)
                    for route in ("raw","shift"):
                        # Analytic zeros have already been validated in the main trial.
                        if route=="shift" and u<0:
                            continue
                        t=u+a if route=="raw" else u
                        for budget in BUDGETS:
                            for alg in (fixed,modified):
                                calls=0
                                def evaluate(s):
                                    nonlocal calls
                                    calls+=1
                                    return transform(family,s)*(m.exp(-a*s) if route=="raw" else 1)
                                value=alg(t,budget,evaluate)
                                assert calls==budget
                                yield {"family":family,"delay":delay,"offset":offset,"path":route,
                                       "method":alg.__name__,"calls":calls,"dps":DIGITS,
                                       "estimate":m.nstr(value,DIGITS+12),"reference":m.nstr(truth,242),
                                       "abs_error":m.nstr(abs(value-truth),22)}


def figure(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(12,4.3),layout="constrained")
    fig.suptitle("When changing the contour changes the answer",weight="bold",fontsize=17)
    for ax,(family,a,u,route,title) in zip(axes,(
        ("decay","0","1","raw","Single real pole\nundelayed, t = 1"),
        ("decay","4","-.1","raw","Before arrival\ndelay 4, offset −0.1"),
        ("ring","4","6","shift","Complex pole pair\ndelay removed, offset 6"),
    )):
        for alg,color in (("fixed","#36577e"),("modified","#ad492e")):
            part=[r for r in rows if (r["family"],r["delay"],r["offset"],r["path"],r["method"])==(family,a,u,route,alg)]
            ax.plot([r["calls"] for r in part],[float(m.log10(m.mpf(r["abs_error"]))) for r in part],
                    marker="o",color=color,label=alg)
        ax.set_title(title,fontsize=11)
        ax.set_xticks(BUDGETS)
        ax.set_xlabel("Transform calls")
        ax.set_ylabel("log₁₀ absolute error")
        ax.grid(alpha=.2)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].legend(frameon=False)
    fig.savefig(path,dpi=145)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    folder=parser.parse_args().folder
    folder.mkdir(parents=True,exist_ok=True)
    rows=list(experiment())
    calibration = [r for r in rows if r["family"]=="decay" and r["delay"]=="0" and
                   r["offset"]=="1" and r["method"]=="modified" and r["path"]=="raw"]
    assert len(calibration)==len(BUDGETS) and all(m.mpf(r["abs_error"])<m.mpf("1e-16") for r in calibration)
    with (folder/"contours.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,rows[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    figure(rows,folder/"contours.png")
    # Check the main trial's extreme diffusion errors against a second truth
    # route using high-precision Gaussian quadrature, independently of erfc.
    with (folder/"samples.csv").open() as stream:
        samples=list(csv.DictReader(stream))
    verified=0
    with m.workdps(224):
        for r in samples:
            if (r["split"],r["method"],r["offset"]) not in {
                    ("joint_holdout","talbot",".001"),("joint_holdout","talbot","3.16227766")}:
                continue
            difference=abs(m.mpf(r["estimate"])-reference("diffusion",r["offset"]))
            assert m.almosteq(difference,m.mpf(r["scaled_abs_error"]),rel_eps=m.mpf("1e-18"),abs_eps=0)
            verified+=1
    print(f"{len(rows)} matched-precision inversions; {verified} main-trial diffusion errors checked by quadrature")


if __name__=="__main__":
    main()

"""Independent work integrals and local asymptotics for the energy landscape."""
from decimal import Decimal
from math import hypot, nextafter, sqrt
from scipy.integrate import quad
from arch import Arch
from energy import LEVELS, stationary_points


def physical_restoring_force(x, h):
    # Full span and axial rigidity both one. Resolve axial strain forces vertically.
    l0 = hypot(.5,h)
    z = h*(1-x)
    length = hypot(.5,z)
    return 2*(l0-length)/l0*z/length/(2*h)**3


def check():
    max_area_error = max_stationarity = max_local_ratio_error = 0.
    n_energies = n_barriers = 0
    for h in [.025,.075,.15]:
        arch = Arch(h)
        for factor in LEVELS:
            states = stationary_points(h,factor)
            equilibrium = [s["state"] for s in states]
            if abs(factor)<1:
                assert equilibrium == ["minimum","maximum","minimum"]
            elif abs(factor)==1:
                assert sorted(equilibrium)==["fold","minimum"]
            else:
                assert equilibrium==["minimum"]
            reflected = list(reversed(stationary_points(h,-factor)))
            for row,mirror in zip(states,reflected):
                x,p = row["x"],row["p"]
                assert abs(x+mirror["x"]-2)<2e-15
                # Recover absolute potential by work from the undeformed apex.
                restoring = lambda q: physical_restoring_force(q,h)-p
                energy = quad(restoring,0,x,epsabs=1e-12,epsrel=1e-12)[0]
                max_area_error=max(max_area_error,abs(energy-row["potential"]))
                max_stationarity=max(max_stationarity,abs(restoring(x)))
                n_energies+=1
                delta=1e-4
                left,right=restoring(x-delta),restoring(x+delta)
                if row["state"]=="fold":
                    assert (left<0 and right<0) if p>0 else (left>0 and right>0)
                    assert row["barrier"]==0 and row["barrier_status"]=="merged"
                elif row["state"]=="minimum":
                    assert left<0<right
                else:
                    assert left>0>right
                if row["barrier_status"]=="to_maximum":
                    maximum=states[1]["x"]
                    work=quad(restoring,x,maximum,epsabs=1e-12,epsrel=1e-12)[0]
                    assert row["barrier"]>0 and abs(row["barrier"]-mirror["barrier"])<1e-14
                    max_area_error=max(max_area_error,abs(work-row["barrier"]))
                    n_barriers+=1
            if abs(factor)>=1:
                assert all(s["barrier"] is None for s in states if s["state"]=="minimum")
        barriers=[stationary_points(h,q)[0]["barrier"] for q in [0,.75,.95,.99,1]]
        assert all(a>b for a,b in zip(barriers,barriers[1:]))
        # Taylor expansion of force at the peak gives a cubic normal form for potential.
        fold=arch.peak_x
        y=arch.r*(1-fold)
        bend=6*y/(arch.r*hypot(1,y)**5)
        for q in [1-1e-8,nextafter(1.,0.)]:
            delta_p=float(1-Decimal(str(q)))*arch.load(fold)
            predicted=4*sqrt(2)/(3*sqrt(bend))*delta_p**1.5
            actual=stationary_points(h,q)[0]["barrier"]
            max_local_ratio_error=max(max_local_ratio_error,abs(actual/predicted-1))
    assert max_area_error<1e-10 and max_stationarity<1e-10 and max_local_ratio_error<1e-7
    print(f"{n_energies} equilibria, derivative sign sampled on both sides; "
          f"max independent force residual {max_stationarity:.4g}")
    print(f"{n_barriers} finite positive barriers integrated from rod forces; "
          f"max absolute work/energy discrepancy {max_area_error:.4g}")
    print(f"33 reflected configurations; 6 near-fold barriers compared with cubic expansion, "
          f"max relative discrepancy {max_local_ratio_error:.4g}")


if __name__=="__main__":
    check()

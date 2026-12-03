"""Fixed dead-load potential and the energy difference to the intervening maximum."""
from decimal import Decimal, localcontext

LEVELS = (-1.05, -1, -.99, -.95, -.75, 0, .75, .95, .99, 1, 1.05)


def energy_profile(x, r, target):
    """Closed-form potential in units EA h r^3, also usable on NumPy arrays."""
    rest = (1+r*r)**.5
    length = (1+(r*(1-x))**2)**.5
    return (x*(2-x)/(rest+length))**2/rest - target*x


def stationary_points(rise_span, factor):
    """Resolve neighboring stationary points before differencing their energies.

    The input factor is measured relative to the positive peak. Mirror the
    coordinate for negative load, so both folds use the same reference scale.
    """
    if not .005 <= rise_span <= .25 or not -1.25 <= factor <= 1.25:
        raise ValueError("require .005 ≤ rise/span ≤ .25 and |load/peak| ≤ 1.25")
    with localcontext() as context:
        context.prec = 64
        one = Decimal(1)
        r = 2 * Decimal(str(rise_span))
        ratio = Decimal(str(factor))
        rest = (1+r*r).sqrt()
        fold_y = ((1+r*r)**(one/3)-1).sqrt()
        fold = 1-fold_y/r

        def load(x):
            length = (1+(r*(1-x))**2).sqrt()
            return 2*(1-x)*x*(2-x)/(rest*length*(rest+length))

        magnitude = abs(ratio)*load(fold)
        target = magnitude.copy_sign(ratio)
        # |factor| ≤ 1.25 puts the outer root below x=3 on the positive-load side.
        def solve(lo, hi):
            left = load(lo)-magnitude
            for _ in range(166):
                mid = (lo+hi)/2
                value = load(mid)-magnitude
                if value == 0:
                    return mid
                if (value>0) == (left>0):
                    lo, left = mid, value
                else:
                    hi = mid
            return (lo+hi)/2

        if ratio == 0:
            states = [(Decimal(0),"minimum"), (one,"maximum"), (Decimal(2),"minimum")]
        else:
            states = []
            if abs(ratio) < 1:
                states.extend([(solve(Decimal(0),fold),"minimum"),
                               (solve(fold,one),"maximum")])
            elif abs(ratio) == 1:
                states.append((fold,"fold"))
            states.append((solve(Decimal(2),Decimal(3)),"minimum"))
        if ratio < 0:
            states = [(2-x,kind) for x,kind in reversed(states)]
        rows = []
        for x, kind in states:
            length = (1+(r*(1-x))**2).sqrt()
            curvature = 2*(one/rest-one/length**3)/(r*r)
            potential = (x*(2-x)/(rest+length))**2/rest-target*x
            rows.append(dict(factor=float(ratio), p=float(target), x=float(x),
                             state=kind, curvature=0. if kind=="fold" else float(curvature), potential=potential,
                             barrier=None, barrier_status="single_well"))
        saddle = next((row for row in rows if row["state"]=="maximum"), None)
        for row in rows:
            if saddle is not None:
                if row["state"]=="minimum":
                    row["barrier"] = float(saddle["potential"] - row["potential"])
                    row["barrier_status"] = "to_maximum"
                else:
                    row["barrier_status"] = "dividing_maximum"
            elif row["state"]=="fold":
                row.update(barrier=0.,barrier_status="merged")
        for row in rows:
            row["potential"] = float(row["potential"])
        return rows


def barrier_curve(height):
    points = []
    for i in range(41):
        factor = i/40
        states = stationary_points(height,factor)
        points.append(dict(factor=factor, upper=states[0]["barrier"],
                           inverted=states[-1]["barrier"]))
    return points


def energy_figure(path, arch, factor, rows, curve):
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    from matplotlib import pyplot as plt
    fig, (left,right) = plt.subplots(1,2,figsize=(10,4.5), layout="constrained",
                                     gridspec_kw={"width_ratios":[1.6,1]})
    paper, ink, teal, copper = "#faf8f1", "#252c30", "#007c76", "#ad4c25"
    fig.set_facecolor(paper)
    for ax in [left,right]:
        ax.set_facecolor(paper)
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
    x = np.linspace(min(-.22,rows[0]["x"]-.15),max(2.22,rows[-1]["x"]+.15),420)
    left.plot(x,energy_profile(x,arch.r,rows[0]["p"]),color=ink,lw=2.5)
    for kind, marker, color in [("minimum","o",teal),("maximum","^",copper),("fold","D","#6550a0")]:
        group=[q for q in rows if q["state"]==kind]
        if group:
            left.scatter([q["x"] for q in group],[q["potential"] for q in group],
                         marker=marker,color=color,s=55,zorder=5,label=kind.title())
    left.set(title=f"Fixed load  ·  {factor:g} × peak", xlabel="Displacement   u/h",
             ylabel="Total potential   Π / (EA h r³)")
    left.legend(frameon=False)
    # Compute the full well depth curve using the load as control, including coalescence.
    right.plot([s["factor"] for s in curve[:-1]], [s["inverted"] for s in curve[:-1]],
               color=copper, label="From inverted well",lw=2)
    right.plot([s["factor"] for s in curve], [s["upper"] for s in curve],
               color=teal,label="From upper well",lw=2)
    right.scatter(1,0,color=teal,s=45,zorder=5)
    right.set(title="Energy needed to reach the maximum",xlabel="Positive load / peak",
              ylabel="Barrier   ΔΠ / (EA h r³)")
    right.legend(frameon=False,fontsize=8)
    fig.suptitle(f"Energy landscape of the two-bar arch     ·     rise/span = {arch.rise_span:g}",
                 fontsize=14)
    fig.savefig(path,dpi=150)
    plt.close(fig)

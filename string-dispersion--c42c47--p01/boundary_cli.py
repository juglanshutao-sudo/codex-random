"""Command-line drivers for the independent checks and grid-selection report."""
import json
import math
from pathlib import Path

import numpy as np
from boundary import grid, periodic_ratios, reference_lambda, select_grid
from outputs import fresh_directory, write_csv
from string_modes import check_resolution, resolution_indicator, solve


def plan(args):
    trials, modes = select_grid(args.family, args.amplitude, args.weight, args.through_mode,
                                args.max_elements, args.max_error_pct)
    result = trials[-1]["verdict"] if trials else "empty"
    selected = trials[-1]["elements"] if result == "pass" else None
    previous = next((row for row in reversed(trials) if row["verdict"] == "fail"), None)
    summary = dict(family=args.family, amplitude=args.amplitude, weight=args.weight,
                   through_mode=args.through_mode, max_elements=args.max_elements,
                   tolerance_pct=args.max_error_pct, status=result,
                   first_passing_elements=selected, last_failing_candidate=previous,
                   tested_count=len(trials))
    with fresh_directory(args.out) as out:
        if trials:
            write_csv(out/"candidates.csv",trials)
        if modes:
            write_csv(out/"band.csv",modes)
        (out/"selection.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))
    if result != "pass":
        raise SystemExit(3)


def audit(args):
    low = []
    for tag, family, amplitude, counts in [
        ("uniform","uniform",0.,[12,24,48,96]),
        ("alternating","alternating",.5,[12,24,48,96]),
        ("smooth A","smooth",.6,[12,24,48,96]),
        ("smooth B","smooth",.095*2*np.pi,[16,32,64,128])]:
        previous = {}
        for n in counts:
            x = grid(n,family,amplitude)
            s = solve(x,1.,.5)
            for mode in (1,2):
                err = s.error[mode-1]
                ref_hz = math.sqrt(reference_lambda(x,.5,mode))/(2*np.pi)
                order = math.log2(abs(previous[mode]/err)) if mode in previous else ""
                low.append(dict(family=tag, amplitude=amplitude, elements=n, mode=mode,
                                fem_Hz=s.fe[mode-1], independent_Hz=ref_hz,
                                signed_error=err, observed_order=order,
                                solver_discrepancy=abs(s.fe[mode-1]/ref_hz-1)))
                previous[mode] = err
    band = []
    for n in (12,48,96):
        for eps in (0.,.25,.5,-.5):
            for a in (0.,.5,1.):
                s = solve(grid(n,"alternating",eps),1.,a)
                ratios = periodic_ratios(n,eps,a)
                for i,m in enumerate(s.mode):
                    branch = "lower" if m < n//2 else ("upper" if m > n//2 else "center")
                    band.append(dict(elements=n, epsilon=eps, weight=a, mode=m, branch=branch,
                                     fem_Hz=s.fe[i], two_span_Hz=ratios[i]*s.exact[i],
                                     signed_error=s.error[i], relative_discrepancy=abs(s.fe[i]/s.exact[i]/ratios[i]-1)))
    flags = []
    for exponent in (48,52):
        nodes = np.array([0.,.25,.5,.5+2.**(-exponent),.75,1.])
        try:
            check_resolution(nodes)
        except ValueError as exc:
            flags.append(dict(span_exponent=exponent, indicator=resolution_indicator(nodes), result=str(exc)))
        else:
            raise AssertionError("unsafe mesh admitted")
    with fresh_directory(args.out) as out:
        write_csv(out/"mesh_families.csv",low)
        write_csv(out/"two_span.csv",band)
        write_csv(out/"conditioning.csv",flags)
        comparison(low,band,out/"boundary.png")
    print(f"{len(low)} cross-mesh checks, {len(band)} two-span checks, {len(flags)} rejected ill-conditioned grids")


def comparison(low, band, path):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(11.4,4.4),layout="constrained")
    FigureCanvasAgg(fig)
    fig.suptitle("Fixed-end string  |  half consistent, half lumped mass", fontsize=15)
    left,right = fig.subplots(1,2)
    colors = ["#006d78","#365193","#aa3a20"]
    for tag, color, marker in zip(("uniform","alternating","smooth A"), colors, ("o","s","^")):
        rows = [r for r in low if r["family"]==tag and r["mode"]==2]
        label = f"{tag}  (p = {rows[-1]['observed_order']:.2f})"
        left.loglog([r["elements"] for r in rows],[100*abs(r["signed_error"]) for r in rows],
                    marker=marker,color=color,label=label)
    left.set(xticks=[12,24,48,96],xticklabels=["12","24","48","96"],xlabel="Number of elements",
             ylabel="Absolute frequency error (%)",title="Mode 2  /  fixed-index refinement")
    left.legend(frameon=False)
    left.minorticks_off()
    rows = [r for r in band if r["elements"]==96 and r["epsilon"]==.5 and r["weight"]==.5
            and 43<=r["mode"]<=53]
    for branch,color,marker in zip(("lower","center","upper"),colors,("o","D","s")):
        part=[r for r in rows if r["branch"]==branch]
        right.plot([r["mode"] for r in part],[100*r["signed_error"] for r in part],
                   color=color,marker=marker,label=branch)
    right.axhline(0,lw=.7,color="gray")
    right.set(xlabel="Fixed-end mode number",ylabel="Signed frequency error (%)",
              title="96 alternating spans  /  1.5h and 0.5h",xticks=[43,45,47,48,49,51,53])
    right.legend(frameon=False,loc="center right")
    for ax in (left,right):
        ax.grid(alpha=.2)
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(path,dpi=150,metadata={"Software":"String Dispersion Lab"})


def add_commands(sub):
    p = sub.add_parser("plan",help="find first mesh passing every requested mode")
    p.add_argument("--family", choices=["uniform","alternating","smooth"], default="uniform")
    p.add_argument("--amplitude", type=float, default=0., help="alternating span or smooth derivative amplitude")
    p.add_argument("--weight", type=float, default=.5)
    p.add_argument("--through-mode", type=int, required=True)
    p.add_argument("--max-elements", type=int, default=96)
    p.add_argument("--max-error-pct", type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(handler=plan)
    a = sub.add_parser("audit",help="reproduce smooth-mesh counterexamples and two-span spectrum")
    a.add_argument("--out", type=Path, required=True)
    a.set_defaults(handler=audit)

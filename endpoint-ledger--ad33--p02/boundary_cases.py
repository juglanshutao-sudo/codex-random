"""Reproduce the two independent review counterexamples on the current implementation."""
import json

from ledger import Case, Grid, sample_grid


def collect():
    cases = []
    for units in (1, 8, 64):
        for width in (1e-15, 1e-14):
            for side in ("left","right"):
                distance = units * 2**-53
                center = distance if side == "left" else 1-distance
                case = Case("peak", center=center, width=width)
                row = sample_grid(case, Grid(initial=8192, levels=1, budget=16385),
                                  "distance", {})[0][0]
                cases.append(dict(side=side, units=units, center=center, width=width,
                                  estimate=row["estimate"], abs_error=row["abs_error"], calls=row["calls"]))
    poly = sample_grid(Case("polynomial"), Grid(levels=5,tol=1e-20),"distance",{})[0][-1]
    return dict(endpoint_peaks=cases, polynomial={k:poly[k] for k in
                ("level","calls","estimate","abs_error","target","delta_stop","false_stop")})


if __name__ == "__main__":
    print(json.dumps(collect(),indent=2,allow_nan=False))

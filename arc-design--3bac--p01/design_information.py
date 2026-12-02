"""Linearized radius sensitivity for the unweighted geometric fit in Arc Design."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from arc_design import PLANS, allocation


def variance_factors(plan, aperture, touches):
    """Dimensionless variance factors for independent touches and common site effects."""
    sites = allocation(plan, touches)
    angle = np.deg2rad((sites/(touches-1)-1)*aperture/2)
    jac = np.column_stack((np.cos(angle),np.sin(angle),np.ones(touches)))
    if np.linalg.matrix_rank(jac) < 3:
        raise ValueError("nominal design matrix has insufficient numerical rank")
    radius_weights = np.linalg.pinv(jac)[2]
    # Independent perturbations contribute per touch; shared effects contribute per site.
    grouped = np.bincount(sites, weights=radius_weights)
    return float(radius_weights @ radius_weights), float(grouped @ grouped)


def predict(aperture, touches, noise, site_sd):
    factors = {plan: variance_factors(plan, aperture, touches) for plan in PLANS}
    result = {}
    for plan, (touch_factor, site_factor) in factors.items():
        result[plan+"_relative_sd"] = math.hypot(noise*math.sqrt(touch_factor),
                                                 site_sd*math.sqrt(site_factor))
    u_touch, u_site = factors["uniform"]
    t_touch, t_site = factors["three"]
    # Equal nominal linearized variances at tau^2 = sigma^2 (u_t − t_t)/(t_s − u_s).
    delta_site = t_site-u_site
    ratio_sq = (u_touch-t_touch)/delta_site if delta_site != 0 else None
    result["crossover_site_sd_over_radius"] = (noise*math.sqrt(ratio_sq)
                                               if ratio_sq is not None and ratio_sq > 0 else None)
    return result


def compare(raw_path):
    with raw_path.open(newline="", encoding="utf-8") as f:
        cells = {}
        for row in csv.DictReader(f):
            if row["scenario"] in ("ideal","site"):
                key = (float(row["aperture"]),row["scenario"],int(row["touches"]),float(row["noise"]))
                cells.setdefault(key, []).append(row)
    output = []
    for (span, scenario, touches, noise), rows in cells.items():
        forecast = predict(span, touches, noise, .005 if scenario == "site" else 0)
        for plan in PLANS:
            errors = [float(row[plan+"_relative_error"]) for row in rows if row[plan+"_status"] == "ok"]
            if errors:
                # For a centered Gaussian, the 15.8655–84.1345 percentile half-width equals SD.
                low, high = np.quantile(errors, [.158655253931457,.841344746068543])
                width = float((high-low)/2)
            else:
                width = None
            output.append({"aperture":span,"scenario":scenario,"plan":plan,
                           "attempted":len(rows),"successful":len(errors),
                           "linearized_relative_sd":forecast[plan+"_relative_sd"],
                           "empirical_central_halfwidth":width,
                           "crossover_site_sd_over_radius":forecast["crossover_site_sd_over_radius"]})
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd",required=True)
    p = commands.add_parser("predict",help="compare planned uncertainty before acquisition")
    p.add_argument("--span",type=float,default=60.)
    p.add_argument("--touches",type=int,default=32)
    p.add_argument("--noise",type=float,default=.005,help="per-touch SD / radius")
    p.add_argument("--site-sd",type=float,default=.005,help="site-shared radial SD / radius")
    q = commands.add_parser("compare",help="check the local approximation against a sweep's raw CSV")
    q.add_argument("pairs",type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "predict":
            if not 0 < args.span < 360:
                raise ValueError("span must be between 0 and 360 degrees, exclusive")
            if not all(math.isfinite(n) and n >= 0 for n in (args.noise,args.site_sd)):
                raise ValueError("noise and site SD must be finite and nonnegative")
            result = predict(args.span,args.touches,args.noise,args.site_sd)
        else:
            result = compare(args.pairs)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))

"""Select one extra radius boundary under a stated population scenario."""
import argparse
import json
from pathlib import Path

import numpy as np

from sections import SectionModel


def width(row):
    return row["max"]-row["min"]


def compare_cuts(model, target, scenario, candidates):
    p = np.asarray(scenario, dtype=float)
    if (p.shape != model.radii.shape or not np.isfinite(p).all() or np.min(p) < 0
            or abs(p.sum()-1) > 1e-12):
        raise ValueError("scenario must supply one population fraction per radius and sum to one")
    if not candidates or len(set(candidates)) != len(candidates):
        raise ValueError("provide distinct candidate cuts")
    base_y = model.predict(p)
    base = model.equivalent_populations(base_y, p)[target]
    designs = []
    for cut in candidates:
        if not np.isfinite(cut) or not model.edges[0] < cut < model.edges[-1] or cut in model.edges:
            raise ValueError("candidate must be inside a bin and distinct from existing edges")
        alt = SectionModel(model.radii, sorted([*model.edges, cut]))
        y = alt.predict(p)
        row = alt.equivalent_populations(y, p)[target]
        designs.append({"cut": cut, "edges": alt.edges.tolist(), "bin_fractions": y.tolist(),
                        "range": row, "gain_in_width": width(base)-width(row)})
    return {"scenario": p.tolist(), "base_fractions": base_y.tolist(), "base_range": base,
            "candidates_by_gain": sorted(designs, key=lambda d: -d["gain_in_width"])}


def analyze(config):
    m = SectionModel(config["radii"], config["edges"])
    target_radius = config["target_radius"]
    if target_radius not in m.radii:
        raise ValueError("target_radius must be a declared sphere radius")
    target = list(m.radii).index(target_radius)
    if ("counts" in config) == ("probabilities" in config):
        raise ValueError("provide either measured counts or exact model probabilities")
    if "counts" in config:
        obs = m.sampling_range(config["counts"], target, config.get("alpha", .05))
        obs["kind"] = "simultaneous_DKW_CDF"
    else:
        obs = {"kind": "equal_forward", "status": "feasible",
               "range": m.equivalent_populations(config["probabilities"])[target]}
    result = {"target_radius": target_radius, "observation": obs}
    if "scenarios" in config or "candidates" in config:
        if not config.get("scenarios") or not config.get("candidates"):
            raise ValueError("planning needs candidates and at least one population scenario")
        plans = []
        for p in config["scenarios"]:
            plan = compare_cuts(m, target, p, config["candidates"])
            if "counts" in config:
                empirical = np.cumsum(config["counts"])[:-1]/sum(config["counts"])
                predicted = np.cumsum(plan["base_fractions"])[:-1]
                discrepancy = np.max(abs(empirical-predicted), initial=0)
                plan["compatible_with_observation"] = bool(discrepancy <= obs["epsilon"]+1e-10)
            else:
                plan["compatible_with_observation"] = bool(np.allclose(
                    plan["base_fractions"], config["probabilities"], rtol=0, atol=1e-10))
            plans.append(plan)
        result["conditional_plans"] = plans
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bound a number fraction and compare candidate rebinning")
    parser.add_argument("report", type=Path, help="JSON coarse histogram and optional design scenarios")
    arg = parser.parse_args()
    try:
        print(json.dumps(analyze(json.loads(arg.report.read_text())), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, RuntimeError, OSError) as exc:
        parser.exit(2, f"plan error: {exc}\n")

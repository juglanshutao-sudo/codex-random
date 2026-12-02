"""Educational, small-displacement plane truss solver. All results are SI."""
import argparse
import json
import math
import sys
from pathlib import Path
from decimal import Decimal
from fractions import Fraction

from exact_geometry import ExactBudget, coordinate, nullspace

import numpy as np


class ModelError(ValueError):
    def __init__(self, message, kind="input", **detail):
        super().__init__(message)
        self.detail = {"kind": kind, "message": message, **detail}


# Length, force, stress, area -> metres, newtons, pascals, square metres
UNITS = {"m-N-Pa": (1., 1., 1., 1.), "mm-N-MPa": (.001, 1., 1e6, 1e-6),
         "m-kN-kPa": (1., 1000., 1000., 1.)}


def mapping(value, where):
    if not isinstance(value, dict) or any(not str(key).strip() for key in value):
        raise ModelError(f"{where}: expected an object with nonempty names")
    return value


def fields(obj, expected, where):
    mapping(obj, where)
    if set(obj) != set(expected):
        raise ModelError(f"{where}: expected fields {', '.join(expected)}")


def pair(value, where):
    if not isinstance(value, list) or len(value) != 2:
        raise ModelError(f"{where}: expected a pair")
    return value


def number(value, where):
    if type(value) not in (float, int, Decimal) or not math.isfinite(value):
        raise ModelError(f"{where}: expected a finite number")
    return float(value)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ModelError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def exact_point(point, name):
    result = []
    for value in pair(point, name):
        if type(value) not in (int,float,Decimal):
            raise ModelError(f"{name}: expected finite numeric coordinates")
        if (isinstance(value,float) and not math.isfinite(value)) or (isinstance(value,Decimal) and not value.is_finite()):
            raise ModelError(f"{name}: expected finite numeric coordinates")
        try:
            result.append(coordinate(value))
        except ExactBudget:
            raise ModelError(f"{name}: coordinate exceeds exact representation budget",
                             "coordinate_range") from None
    return result


def metre_vector(exact_delta, where):
    result = []
    for value in exact_delta:
        try:
            component = float(value)
        except OverflowError:
            raise ModelError(f"{where}: coordinate difference in metres exceeds floating-point range",
                             "coordinate_range") from None
        if component == 0 and value != 0:
            raise ModelError(f"{where}: nonzero offset in metres is below floating-point resolution",
                             "coordinate_resolution")
        result.append(component)
    return np.array(result)


def build(data):
    fields(data, ["units","nodes","members","supports","cases"], "model")
    units = data["units"]
    if not isinstance(units, str) or units not in UNITS:
        raise ModelError(f"units must be one of {list(UNITS)}")
    _, force_unit, stress_unit, area_unit = UNITS[units]
    nodes = mapping(data["nodes"], "nodes")
    members = mapping(data["members"], "members")
    if not nodes or not members:
        raise ModelError("nodes and members must be nonempty")
    index = {name:i for i, name in enumerate(nodes)}
    # Subtract the original coordinates exactly, then convert the displacement to SI.
    # Use the exact unit ratio. Rounding each absolute coordinate would change member slopes.
    divisor = 1000 if units == "mm-N-MPa" else 1
    points = [exact_point(point,name) for name,point in nodes.items()]
    exact_arms = [[(v-origin)/divisor for v,origin in zip(point,points[0])] for point in points]
    arms = np.array([metre_vector(arm,"moment arm") for arm in exact_arms])
    lost_arm_precision = False
    width = 2*len(nodes)
    compatibility = np.zeros((len(members), width))
    weights = np.empty(len(members))
    for row, (name, member) in enumerate(members.items()):
        fields(member, ["nodes", "E", "A"], name)
        ends = pair(member["nodes"], name)
        if any(not isinstance(n, str) or n not in nodes for n in ends):
            raise ModelError(f"{name}: unknown endpoint")
        i, j = [index[n] for n in ends]
        delta = metre_vector([(b-a)/divisor for a,b in zip(points[i],points[j])], name)
        # If distant arms hide local member geometry, summing two floating-point
        # dot products can erase local couples. Retain exact arms for that case.
        with np.errstate(over="ignore"):
            arm_delta = arms[j]-arms[i]
            if not np.allclose(arm_delta, delta, rtol=8*np.finfo(float).eps, atol=0.):
                lost_arm_precision = True
            length = np.hypot(*delta)
        if not math.isfinite(length):
            raise ModelError(f"{name}: member length exceeds floating-point range", "coordinate_range")
        if length == 0:
            raise ModelError(f"{name}: zero member length")
        area = number(member["A"], name)*area_unit
        modulus = number(member["E"], name)*stress_unit
        if area <= 0 or modulus <= 0:
            raise ModelError(f"{name}: E and A must be positive")
        weights[row] = area*modulus/length
        if not math.isfinite(weights[row]) or weights[row] <= 0:
            raise ModelError(f"{name}: axial stiffness outside floating-point range")
        direction = delta/length
        compatibility[row, 2*i:2*i+2] = -direction
        compatibility[row, 2*j:2*j+2] = direction
    fixed = np.zeros(width, dtype=bool)
    for name, axes in mapping(data["supports"], "supports").items():
        if name not in nodes or axes not in ("x","y","xy"):
            raise ModelError(f"supports.{name}: expected known node and x, y, or xy")
        for axis in axes:
            fixed[2*index[name]+int(axis == "y")] = True
    loads = {}
    for case, entries in mapping(data["cases"], "cases").items():
        force = np.zeros(width)
        for name, values in mapping(entries, case).items():
            if name not in index:
                raise ModelError(f"{case}: unknown loaded node {name}")
            i = index[name]
            force[2*i:2*i+2] = [number(x, case)*force_unit for x in pair(values, case)]
        loads[case] = force
    if not loads:
        raise ModelError("at least one load case is required")
    return arms, exact_arms if lost_arm_precision else None, compatibility, weights, fixed, loads


def connected_parts(nodes, members):
    adjacent = {node:[] for node in nodes}
    for row, member in enumerate(members.values()):
        a,b = member["nodes"]
        adjacent[a].append((b,row))
        adjacent[b].append((a,row))
    seen = set()
    for start in nodes:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        group, rows = [], set()
        while stack:
            node = stack.pop()
            group.append(node)
            for neighbor,row in adjacent[node]:
                rows.add(row)
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        yield group, sorted(rows)


def check_components(data, compatibility, fixed, labels):
    nodes = list(data["nodes"])
    members = list(data["members"])
    index = {name:i for i,name in enumerate(nodes)}
    reports = []
    last_mode = None
    for group, rows in connected_parts(nodes, data["members"]):
        indices = sorted(index[n] for n in group)
        dofs = [2*i+j for i in indices for j in (0,1)]
        free = [i for i in dofs if not fixed[i]]
        block = compatibility[np.ix_(rows,free)]
        member_names = [members[i] for i in rows]
        # Only an exact coordinate check may promote a numerically small singular
        # value to an actual zero-energy motion. Scaling each row by L is rank-preserving.
        singular = np.linalg.svd(block, compute_uv=False)
        threshold = singular.max(initial=0)*max(block.shape)*np.finfo(float).eps
        numerical_rank = int(np.count_nonzero(singular>threshold))
        rank, method = numerical_rank, "numerical_full_rank"
        modes = []
        if numerical_rank < len(free):
            try:
                rank, basis = nullspace(data["nodes"], member_names, data["members"],
                                        [labels[i] for i in free])
            except ExactBudget:
                rank, method = None, "exact_budget_exceeded"
            else:
                method = "exact_rational"
                for rational_vector in basis:
                    vector = np.array(rational_vector, dtype=float)
                    displacement = {labels[i]:float(x) for i,x in zip(free,vector) if x != 0}
                    # Supply exact coefficients too, including values beyond display precision.
                    exact = {labels[i]:str(x) for i,x in zip(free,rational_vector) if x}
                    modes.append({"displacement":displacement,"rational_displacement":exact,
                                  "max_abs_extension":float(np.max(abs(block @ vector),initial=0.))})
                    last_mode = displacement
        reports.append({"nodes":[nodes[i] for i in indices], "members":member_names,
                        "fixed_dofs":[labels[i] for i in dofs if fixed[i]], "free_dofs":len(free),
                        "numerical_rank":numerical_rank, "rank_method":method,
                        "rank":rank, "nullity":None if rank is None else len(free)-rank, "modes":modes})
    if any(part["rank"] is None for part in reports):
        raise ModelError("numerical rank loss; exact rank unresolved within diagnostic budget",
                         "unresolved_rank", components=reports)
    total_rank = sum(part["rank"] for part in reports)
    if last_mode is not None:
        raise ModelError("free displacement can leave all member lengths unchanged to first order",
                         "mechanism", rank=total_rank, nullity=int(np.count_nonzero(~fixed))-total_rank,
                         mode=last_mode, components=reports)
    if any(part["rank"] > part["numerical_rank"] for part in reports):
        raise ModelError("exact coordinate rank exceeds the resolved numerical rank; displacement unavailable",
                         "ill_conditioned", rank=total_rank, nullity=0, components=reports)


def reduced_stiffness(compatibility, weights):
    columns = compatibility.shape[1]
    if columns == 0:
        return np.empty((0,0)), 1.
    stiffness = compatibility.T @ (weights[:,None]*compatibility)
    eig = np.linalg.eigvalsh(stiffness)
    ratio = eig[0]/eig[-1]
    if ratio <= columns*np.finfo(float).eps:
        raise ModelError("stiffness numerically singular at working precision",
                         "ill_conditioned", min_max_eigen_ratio=float(ratio))
    return stiffness, float(1/ratio)


def solve(data, case=None, work=None):
    arms, exact_arms, c, weights, fixed, loads = build(data)
    selected = tuple(work) if work is not None else (case,) if case is not None else tuple(loads)
    for name in selected:
        if name not in loads:
            raise ModelError(f"unknown load case {name!r}")
    idx = np.flatnonzero(~fixed)
    labels = [f"{name}.{axis}" for name in data["nodes"] for axis in "xy"]
    check_components(data, c, fixed, labels)
    stiffness, cond = reduced_stiffness(c[:,idx], weights)
    result = {"input_units": data["units"], "free_dofs": len(idx), "condition_Kff":cond,
              "warning": "poor conditioning" if cond > 1e8 else None, "cases": {}}

    def nodal(vec):
        return {name:vec[2*i:2*i+2].tolist() for i, name in enumerate(data["nodes"])}

    for name, force in loads.items():
        if name not in selected:
            continue
        displacement = np.zeros_like(force)
        if len(idx):
            displacement[idx] = np.linalg.solve(stiffness, force[idx])
        extension = c @ displacement
        axial = weights*extension
        residual = c.T @ axial - force
        reaction = np.where(fixed, residual, 0.)
        external = (reaction+force).reshape(-1,2)
        if exact_arms is None:
            moment = float(arms[:,0] @ external[:,1] - arms[:,1] @ external[:,0])
        else:
            # Force values are the binary64 reactions actually reported, kept
            # exact for this sum to avoid premature loss of the smaller moment.
            moment = float(sum(x*Fraction(float(fy)) - y*Fraction(float(fx))
                               for (x,y),(fx,fy) in zip(exact_arms,external)))
        result["cases"][name] = {
            "displacement_m": nodal(displacement), "reaction_N": nodal(reaction),
            "axial_N": dict(zip(data["members"], axial.tolist())),
            "extension_m": dict(zip(data["members"], extension.tolist())),
            "strain_energy_J": float(axial @ extension / 2),
            "force_residual_N": external.sum(axis=0).tolist(),
            "moment_residual_Nm": moment,
            "free_residual_max_N": float(np.max(abs(residual[idx]), initial=0.))}
    if work is not None:
        a,b = work
        left,right = result["cases"][a],result["cases"][b]
        # Nodal vectors have the same order as the model, and are expressed in SI.
        ua = np.array(list(left["displacement_m"].values())).ravel()
        ub = np.array(list(right["displacement_m"].values())).ravel()
        wab = float(loads[a] @ ub)
        wba = float(loads[b] @ ua)
        internal = math.fsum(n*right["extension_m"][m] for m,n in left["axial_N"].items())
        result["mutual_work"] = {"case_a":a, "case_b":b, "force_a_on_displacement_b_J":wab,
                                "force_b_on_displacement_a_J":wba, "axial_a_on_extension_b_J":internal,
                                "max_abs_difference_J":max(wab,wba,internal)-min(wab,wba,internal)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="JSON file, or - for stdin")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", help="emit one named load case (default: all)")
    group.add_argument("--work", nargs=2, metavar=("CASE_A","CASE_B"),
                       help="compare reciprocal external work and member internal work (joules)")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.model == "-" else Path(args.model).read_text(encoding="utf-8")
        data = json.loads(raw, object_pairs_hook=unique, parse_float=Decimal)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            result = solve(data, args.case, args.work)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, OSError, np.linalg.LinAlgError, FloatingPointError, OverflowError) as err:
        print(json.dumps(getattr(err, "detail", {"kind":"error", "message":str(err)}),
                         ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

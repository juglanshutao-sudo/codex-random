"""Educational, small-displacement plane truss solver. All results are SI."""
import argparse
import json
import math
import sys
from pathlib import Path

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
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ModelError(f"{where}: expected a finite number")
    return float(value)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ModelError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def build(data):
    fields(data, ["units","nodes","members","supports","cases"], "model")
    units = data["units"]
    if not isinstance(units, str) or units not in UNITS:
        raise ModelError(f"units must be one of {list(UNITS)}")
    length_unit, force_unit, stress_unit, area_unit = UNITS[units]
    nodes = mapping(data["nodes"], "nodes")
    members = mapping(data["members"], "members")
    if not nodes or not members:
        raise ModelError("nodes and members must be nonempty")
    index = {name:i for i, name in enumerate(nodes)}
    coords = np.array([[number(x, name) for x in pair(point, name)]
                       for name, point in nodes.items()]) * length_unit
    width = 2*len(nodes)
    compatibility = np.zeros((len(members), width))
    weights = np.empty(len(members))
    for row, (name, member) in enumerate(members.items()):
        fields(member, ["nodes", "E", "A"], name)
        ends = pair(member["nodes"], name)
        if any(not isinstance(n, str) or n not in nodes for n in ends):
            raise ModelError(f"{name}: unknown endpoint")
        i, j = [index[n] for n in ends]
        delta = coords[j] - coords[i]
        length = np.hypot(*delta)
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
    return coords, compatibility, weights, fixed, loads


def check_rank(compatibility, weights, labels):
    columns = compatibility.shape[1]
    if columns == 0:
        return np.empty((0,0)), 1.
    # A wide matrix needs full Vh to reveal all independent mechanisms.
    _, singular, vectors = np.linalg.svd(compatibility, full_matrices=columns > len(weights))
    rank = int(np.count_nonzero(singular > singular[0]*max(compatibility.shape)*np.finfo(float).eps))
    if rank < columns:
        mode = vectors[-1] / max(abs(vectors[-1]))
        raise ModelError("free displacement can leave all member lengths unchanged to first order",
                         "mechanism", rank=rank, nullity=columns-rank,
                         mode={name:float(x) for name, x in zip(labels, mode) if abs(x)>1e-8})
    stiffness = compatibility.T @ (weights[:,None]*compatibility)
    eig = np.linalg.eigvalsh(stiffness)
    ratio = eig[0]/eig[-1]
    if ratio <= columns*np.finfo(float).eps:
        raise ModelError("stiffness numerically singular despite full geometric rank",
                         "ill_conditioned", min_max_eigen_ratio=float(ratio))
    return stiffness, float(1/ratio)


def solve(data, case=None):
    coords, c, weights, fixed, loads = build(data)
    if case is not None and case not in loads:
        raise ModelError(f"unknown load case {case!r}")
    idx = np.flatnonzero(~fixed)
    labels = [f"{name}.{axis}" for name in data["nodes"] for axis in "xy"]
    stiffness, cond = check_rank(c[:,idx], weights, [labels[i] for i in idx])
    result = {"input_units": data["units"], "free_dofs": len(idx), "condition_Kff":cond,
              "warning": "poor conditioning" if cond > 1e8 else None, "cases": {}}

    def nodal(vec):
        return {name:vec[2*i:2*i+2].tolist() for i, name in enumerate(data["nodes"])}

    for name, force in loads.items():
        if case is not None and name != case:
            continue
        displacement = np.zeros_like(force)
        if len(idx):
            displacement[idx] = np.linalg.solve(stiffness, force[idx])
        extension = c @ displacement
        axial = weights*extension
        residual = c.T @ axial - force
        reaction = np.where(fixed, residual, 0.)
        external = (reaction+force).reshape(-1,2)
        arms = coords - coords[0]
        result["cases"][name] = {
            "displacement_m": nodal(displacement), "reaction_N": nodal(reaction),
            "axial_N": dict(zip(data["members"], axial.tolist())),
            "extension_m": dict(zip(data["members"], extension.tolist())),
            "strain_energy_J": float(axial @ extension / 2),
            "force_residual_N": external.sum(axis=0).tolist(),
            "moment_residual_Nm": float(arms[:,0] @ external[:,1] - arms[:,1] @ external[:,0]),
            "free_residual_max_N": float(np.max(abs(residual[idx]), initial=0.))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="JSON file, or - for stdin")
    parser.add_argument("--case", help="emit one named load case (default: all)")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.model == "-" else Path(args.model).read_text(encoding="utf-8")
        data = json.loads(raw, object_pairs_hook=unique)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            result = solve(data, args.case)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, OSError, np.linalg.LinAlgError, FloatingPointError, OverflowError) as err:
        print(json.dumps(getattr(err, "detail", {"kind":"error", "message":str(err)}),
                         ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

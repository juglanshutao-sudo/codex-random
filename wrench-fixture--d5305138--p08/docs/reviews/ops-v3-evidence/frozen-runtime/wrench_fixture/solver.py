"""Exact planar Coulomb-edge LPs with bounded normals and independent checks."""
from itertools import product
import math
from types import SimpleNamespace
import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull
from .model import DesignError, vector
from .verify import verify_allocation, verify_witness

OPTIONS = {"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9, "time_limit": 30.0}


def _lp(c, **kwargs):
    try:
        return linprog(c, method="highs", options=OPTIONS, **kwargs)
    except (ValueError, FloatingPointError) as exc:
        return SimpleNamespace(status=4, message=str(exc), x=None)


def _system(design, wrench=(0, 0, 0)):
    active = [c for c in design.contacts if c.available]
    length = max(1e-3, *(math.hypot(c.position[0] - design.reference_origin[0], c.position[1] - design.reference_origin[1]) for c in design.contacts))
    columns = []
    for c in active:
        nx, ny = c.normal
        rx, ry = np.asarray(c.position) - design.reference_origin
        for sign in (-1, 1):
            fx, fy = nx - sign * c.mu * ny, ny + sign * c.mu * nx
            columns.append([fx, fy, rx * fy - ry * fx])
    W = np.asarray(columns, dtype=float).T if columns else np.zeros((3, 0))
    A = np.array([1.0, 1.0, 1 / length])[:, None] * W
    force = max(1.0, *(c.normal_cap for c in active), *abs(np.asarray(wrench) / [1, 1, length]))
    B = np.zeros((len(active), 2 * len(active)))
    for i in range(len(active)):
        B[i, 2 * i:2 * i + 2] = 1
    caps = np.array([c.normal_cap / force for c in active])
    return active, W, A, B, caps, length, force


def _allocation(design, active, coefficients):
    pairs = {c.id: coefficients[2 * i:2 * i + 2] for i, c in enumerate(active)}
    rows = []
    for c in design.contacts:
        lo, hi = pairs.get(c.id, [0.0, 0.0])
        normal, tangent = float(lo + hi), float(c.mu * (hi - lo))
        nx, ny = c.normal
        rows.append({"id": c.id, "enabled": c.enabled, "available": c.available,
                     "force_n": [normal * nx - tangent * ny, normal * ny + tangent * nx],
                     "normal_n": normal, "tangent_n": tangent, "normal_cap_n": c.normal_cap,
                     "cap_utilization": normal / c.normal_cap if c.normal_cap else None,
                     "edge_coefficients_n": [float(lo), float(hi)]})
    return rows


def separation_witness(design, wrench):
    active, W, A, B, caps, length, force = _system(design, wrench)
    target = -np.asarray(wrench) / [force, force, force * length]
    count = len(active)
    constraint = np.zeros((2 * count, 3 + count))
    for j in range(2 * count):
        constraint[j, :3] = A[:, j]
        constraint[j, 3 + j // 2] = -1
    result = _lp(np.r_[-target, caps], A_ub=constraint if count else None,
                 b_ub=np.zeros(2 * count) if count else None,
                 bounds=[(-1, 1)] * 3 + [(0, None)] * count)
    if result.status != 0:
        return {"verified": False, "solver_status": int(result.status), "message": str(result.message)}
    y = result.x[:3] / [force, force, force * length]
    witness = {"covector": y.tolist(), "covector_units": ["1/N", "1/N", "1/(N*m)"],
               "target_contact_wrench": (-np.asarray(wrench)).tolist(), "solver_status": 0}
    check = verify_witness(design, wrench, witness)
    return {**witness, "verified": check["passed"], "verification": check}


def _diagnose(design, wrench):
    active, W, A, B, caps, length, force = _system(design, wrench)
    if not active:
        return "no_available_contacts"
    b = -np.asarray(wrench) / [force, force, force * length]
    unlimited = _lp(np.ones(W.shape[1]), A_eq=A, b_eq=b, bounds=(0, None))
    if unlimited.status == 0:
        if verify_allocation(design, wrench, _allocation(design, active, unlimited.x * force), enforce_caps=False)["passed"]:
            return "normal_cap_limited"
    columns = []
    for c in active:
        nx, ny = c.normal
        rx, ry = np.asarray(c.position) - design.reference_origin
        for fx, fy in [(nx, ny), (-ny, nx)]:
            columns.append([fx, fy, (rx * fy - ry * fx) / length])
    R = np.asarray(columns).T
    relaxed = _lp(np.zeros(len(columns)), A_eq=R, b_eq=b,
                  bounds=[bound for _ in active for bound in [(0, None), (None, None)]])
    if relaxed.status == 0 and np.max(np.abs(R @ relaxed.x - b)) < 1e-7 and min(relaxed.x[::2]) > -1e-8:
        return "friction_cone_limited"
    return "geometry_or_unilateral_normal_limited"


def solve(design, wrench, diagnose=True):
    wrench = vector(wrench, 3, "external wrench (SI)")
    active, W, A, B, caps, length, force = _system(design, wrench)
    common = {"external_wrench": list(wrench), "objective": "minimum sum of all contact normal forces",
              "units": {"force": "N", "moment": "N*m"}, "total_normal_n": None}
    if not active:
        rows = _allocation(design, [], [])
        check = verify_allocation(design, wrench, rows)
        if all(v == 0 for v in wrench):
            return {**common, "status": "feasible", "contacts": rows, "solver_status": None, "total_normal_n": 0.0, "verification": check}
        witness = separation_witness(design, wrench)
        return {**common, "status": "infeasible_certified" if witness["verified"] else "numerical_uncertainty",
                "contacts": [], "solver_status": None, "witness": witness, "limitation": "no_available_contacts"}
    b = -np.asarray(wrench) / [force, force, force * length]
    result = _lp(np.ones(W.shape[1]), A_eq=A, b_eq=b, A_ub=B, b_ub=caps, bounds=(0, None))
    common.update({"solver_status": int(result.status), "solver_message": str(result.message)})
    if result.status == 0:
        rows = _allocation(design, active, result.x * force)
        check = verify_allocation(design, wrench, rows)
        return {**common, "status": "feasible" if check["passed"] else "numerical_uncertainty",
                "total_normal_n": math.fsum(r["normal_n"] for r in rows), "contacts": rows, "verification": check}
    if result.status == 2:
        witness = separation_witness(design, wrench)
        return {**common, "status": "infeasible_certified" if witness.get("verified") else "solver_infeasible_unverified",
                "contacts": [], "witness": witness, "limitation": _diagnose(design, wrench) if diagnose else "not_diagnosed"}
    return {**common, "status": "numerical_uncertainty", "contacts": [], "message": "no verified allocation or separation witness"}


def force_closure(design):
    active, W, A, B, caps, length, force = _system(design)
    rank = int(np.linalg.matrix_rank(A)) if A.size else 0
    common = {"rank": rank, "dimension": 3, "force_closure": False,
              "meaning": "unlimited normals for enabled contacts with positive caps; not bounded load capacity"}
    if rank < 3:
        return {**common, "positive_null_margin": 0.0, "reason": "wrench columns lack three-dimensional rank"}
    k = A.shape[1]
    eq = np.vstack([np.c_[A, np.zeros(3)], np.r_[np.ones(k), 0]])
    result = _lp(np.r_[np.zeros(k), -1.0], A_eq=eq, b_eq=[0, 0, 0, 1],
                 A_ub=np.c_[-np.eye(k), np.ones(k)], b_ub=np.zeros(k), bounds=(0, None))
    if result.status != 0:
        return {**common, "positive_null_margin": 0.0, "solver_status": int(result.status)}
    margin = float(result.x[-1])
    verified = np.max(np.abs(A @ result.x[:-1])) <= 1e-8 and abs(sum(result.x[:-1]) - 1) <= 1e-8
    return {**common, "force_closure": bool(verified and margin > 1e-8), "positive_null_margin": margin,
            "null_weights": result.x[:-1].tolist(), "reason": "full rank plus numerically strict positive normalized null vector" if verified and margin > 1e-8 else "no numerically strict positive null vector"}


def ray_capacity(design, wrench):
    wrench = vector(wrench, 3, "external wrench (SI)")
    if not any(wrench):
        return {"status": "unbounded", "factor": None, "verified": True, "reason": "scaling the zero wrench changes nothing"}
    active, W, A, B, caps, length, force = _system(design, wrench)
    w = np.asarray(wrench) / [force, force, force * length]
    result = _lp(np.r_[np.zeros(W.shape[1]), -1.0], A_eq=np.c_[A, w], b_eq=np.zeros(3),
                 A_ub=np.c_[B, np.zeros(len(active))] if active else None, b_ub=caps if active else None, bounds=(0, None))
    if result.status != 0:
        return {"status": "numerical_uncertainty", "factor": None, "verified": False, "solver_status": int(result.status)}
    factor = float(result.x[-1]) if result.x[-1] != 0 else 0.0
    allocation = _allocation(design, active, result.x[:-1] * force)
    check = verify_allocation(design, [factor * v for v in wrench], allocation)
    verified = factor >= 0 and check["passed"]
    return {"status": "optimal" if verified else "numerical_uncertainty", "factor": factor, "verified": verified,
            "boundary_allocation": allocation, "verification": check,
            "meaning": "maximum alpha>=0 scaling complete external wrench about zero; not a certified safety factor"}


def robust_box(design, wrench, tolerance):
    wrench = vector(wrench, 3, "external wrench (SI)")
    tolerance = vector(tolerance, 3, "tolerance half-widths (SI)")
    if min(tolerance) < 0:
        raise DesignError("tolerance half-widths must be nonnegative")
    offsets = list(product(*[(-v, v) if v else (0.0,) for v in tolerance]))
    vertices = []
    for delta in offsets:
        vertex = [v + d for v, d in zip(wrench, delta)]
        vertices.append({"offset": list(delta), "wrench": vertex, "result": solve(design, vertex, diagnose=False)})
    statuses = {v["result"]["status"] for v in vertices}
    box_status = "feasible" if statuses == {"feasible"} else "infeasible_certified" if "infeasible_certified" in statuses else "unverified"
    common = {"requested_box_status": box_status, "requested_box_feasible": True if box_status == "feasible" else False if box_status == "infeasible_certified" else None,
              "radii": list(tolerance), "vertices": vertices, "scale_margin": None, "margin_verified": False,
              "semantics": "adjustable allocations: each uncertainty realization may select its own contact forces"}
    nominal = solve(design, wrench, diagnose=False)
    if nominal["status"] != "feasible":
        return {**common, "status": "nominal_not_verified_feasible", "nominal": nominal}
    if not any(tolerance):
        return {**common, "status": "unbounded", "margin_verified": True, "reason": "zero-width box"}
    active, W, A, B, caps, length, force = _system(design, wrench)
    m, k, n = len(offsets), A.shape[1], len(active)
    eq, ub = np.zeros((3 * m, k * m + 1)), np.zeros((n * m, k * m + 1))
    b = -np.asarray(wrench) / [force, force, force * length]
    for i, delta in enumerate(offsets):
        eq[3 * i:3 * i + 3, k * i:k * i + k] = A
        eq[3 * i:3 * i + 3, -1] = np.asarray(delta) / [force, force, force * length]
        ub[n * i:n * i + n, k * i:k * i + k] = B
    result = _lp(np.r_[np.zeros(k * m), -1.0], A_eq=eq, b_eq=np.tile(b, m),
                 A_ub=ub if n else None, b_ub=np.tile(caps, m) if n else None, bounds=(0, None))
    if result.status != 0:
        return {**common, "status": "numerical_uncertainty", "solver_status": int(result.status)}
    margin, checks = float(result.x[-1]), []
    for i, delta in enumerate(offsets):
        target = [v + margin * d for v, d in zip(wrench, delta)]
        allocation = _allocation(design, active, result.x[k * i:k * i + k] * force)
        checks.append({"wrench": target, "allocation": allocation, "verification": verify_allocation(design, target, allocation)})
    verified = margin >= 0 and all(c["verification"]["passed"] for c in checks)
    return {**common, "status": "optimal" if verified else "numerical_uncertainty", "scale_margin": margin,
            "margin_verified": verified, "margin_vertices": checks,
            "interpretation": "rho scales every declared half-width about fixed nominal load"}


def force_domain(design, moment=0.0, samples=64):
    if isinstance(samples, bool) or not isinstance(samples, int) or not 8 <= samples <= 720:
        raise DesignError("domain samples must be an integer from 8 to 720")
    moment = vector([0, 0, moment], 3, "slice wrench (SI)")[2]
    active, W, A, B, caps, length, force = _system(design, [0, 0, moment])
    lo = hi = 0.0
    for i, c in enumerate(active):
        values = [0.0, -c.normal_cap * W[2, 2 * i], -c.normal_cap * W[2, 2 * i + 1]]
        lo += min(values)
        hi += max(values)
    common = {"external_moment_nm": moment, "moment_range_nm": [lo, hi], "samples_requested": samples,
              "vertices": [], "support_samples": [], "area_n2": 0.0,
              "approximation": "convex hull of sampled support maximizers; feasible inner polygon, not claimed complete"}
    if moment < lo - 1e-10 or moment > hi + 1e-10:
        return {**common, "status": "empty", "reason": "moment outside exact scalar support interval by more than interval tolerance"}
    if moment < lo or moment > hi:
        return {**common, "status": "numerical_uncertainty", "reason": "moment just outside scalar interval within interval tolerance"}
    if not active:
        return {**common, "status": "feasible", "dimension": 0, "vertices": [[0.0, 0.0]]}
    points, supports = [], []
    for angle in np.linspace(0, 2 * math.pi, samples, endpoint=False):
        direction = np.array([math.cos(angle), math.sin(angle)])
        result = _lp(direction @ W[:2], A_eq=A[2:3], b_eq=[-moment / (force * length)], A_ub=B, b_ub=caps, bounds=(0, None))
        if result.status != 0:
            return {**common, "status": "numerical_uncertainty", "solver_status": int(result.status)}
        coefficients = result.x * force
        point = -W[:2] @ coefficients
        check = verify_allocation(design, [float(point[0]), float(point[1]), moment], _allocation(design, active, coefficients))
        if not check["passed"]:
            return {**common, "status": "numerical_uncertainty", "failed_check": check}
        points.append(point.tolist())
        supports.append({"angle_rad": float(angle), "direction": direction.tolist(), "force_n": point.tolist(),
                         "support_n": float(direction @ point), "verified": True})
    # Deduplicate at ten decimals for plotting, with the same public physical tolerances.
    unique = np.unique(np.round(np.asarray(points), 10), axis=0)
    rank = int(np.linalg.matrix_rank(unique - unique.mean(axis=0))) if len(unique) > 1 else 0
    if rank == 2:
        hull = ConvexHull(unique)
        vertices, area = unique[hull.vertices].tolist(), float(hull.volume)
    elif rank == 1:
        order = np.argsort(unique[:, int(np.argmax(np.ptp(unique, axis=0)))])
        vertices, area = unique[order[[0, -1]]].tolist(), 0.0
    else:
        vertices, area = unique[:1].tolist(), 0.0
    return {**common, "status": "feasible", "dimension": rank, "vertices": vertices, "area_n2": area, "support_samples": supports}

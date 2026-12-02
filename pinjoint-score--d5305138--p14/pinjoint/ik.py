"""Rigid planar CCD with limits and contact-priority root reconciliation.

Angles are relative radians internally. All reports retain the real requested goal.
"""
from __future__ import annotations
import math
import numpy as np
from scipy.optimize import minimize, least_squares

TOLERANCE = 2e-5
CONTACT_TOLERANCE = 2e-4


def rotate(p, angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([c*p[0]-s*p[1], s*p[0]+c*p[1]], dtype=float)


def forward(origin, lengths, angles, rotation=0.0):
    cumulative = np.cumsum(angles) + rotation
    displacements = np.column_stack((np.cos(cumulative), np.sin(cumulative))) * np.asarray(lengths)[:, None]
    return np.vstack([origin, np.asarray(origin) + np.cumsum(displacements, axis=0)])


def _bounded_equivalent(a, lo, hi):
    options = [a + 2*math.pi*k for k in range(-3, 4)]
    feasible = [v for v in options if lo - 1e-10 <= v <= hi + 1e-10]
    return feasible


def two_link_seeds(origin, target, lengths, limits, rotation):
    if len(lengths) != 2:
        return []
    delta = np.asarray(target) - origin
    l1, l2 = lengths
    cosq = (float(delta @ delta)-l1*l1-l2*l2)/(2*l1*l2)
    if not -1-1e-10 <= cosq <= 1+1e-10:
        return []
    beta = math.acos(float(np.clip(cosq, -1, 1)))
    out = []
    for q2 in (beta, -beta):
        q1 = math.atan2(delta[1], delta[0]) - rotation - math.atan2(l2*math.sin(q2), l1+l2*math.cos(q2))
        for a in _bounded_equivalent(q1, *limits[0]):
            for b in _bounded_equivalent(q2, *limits[1]):
                out.append(np.array([a,b]))
    return out


def solve_chain(origin, target, chain, rotation=0.0, previous=None, max_iterations=120):
    origin, target = np.asarray(origin, dtype=float), np.asarray(target, dtype=float)
    lengths = np.asarray(chain["lengths"], dtype=float)
    limits = np.radians(np.asarray(chain["limits"], dtype=float))
    rest = np.radians(np.asarray(chain["rest"], dtype=float))
    reference = np.asarray(previous, dtype=float) if previous is not None else rest
    seeds = two_link_seeds(origin, target, lengths, limits, rotation)
    iterations = 0
    if seeds:
        angles = min(seeds, key=lambda q: float(np.linalg.norm(q-reference)))
        points = forward(origin, lengths, angles, rotation)
    else:
        candidates = [np.clip(reference, limits[:,0], limits[:,1])]
        if np.linalg.norm(reference-rest) > 1e-8:
            candidates.append(rest.copy())
        # A deterministic bent seed handles exactly collinear folded targets.
        bent = np.clip(rest + np.linspace(.03, -.04, len(rest)), limits[:,0], limits[:,1])
        candidates.append(bent)
        best = None
        for seed in candidates:
            q = seed.copy()
            points = forward(origin, lengths, q, rotation)
            prev_error = math.inf
            for _ in range(max_iterations):
                iterations += 1
                for j in range(len(lengths)-1, -1, -1):
                    a, b = points[-1]-points[j], target-points[j]
                    if np.linalg.norm(a) < 1e-14 or np.linalg.norm(b) < 1e-14:
                        continue
                    change = math.atan2(a[0]*b[1]-a[1]*b[0], float(a@b))
                    q[j] = np.clip(q[j]+change, limits[j,0], limits[j,1])
                    points = forward(origin, lengths, q, rotation)
                error = float(np.linalg.norm(points[-1]-target))
                if error <= TOLERANCE or abs(prev_error-error) < 1e-12:
                    break
                prev_error = error
            cost = (error, float(np.linalg.norm(q-reference)))
            if best is None or cost < best[0]:
                best = (cost, q.copy(), points.copy())
        _, angles, points = best
    residual = float(np.linalg.norm(points[-1]-target))
    distance = float(np.linalg.norm(target-origin))
    maximum = float(lengths.sum())
    minimum = float(max(0.0, 2*max(lengths)-maximum))
    outside = distance > maximum+TOLERANCE or distance < minimum-TOLERANCE
    if residual <= TOLERANCE:
        status = "reached"
    elif outside:
        status = "outside_length_reach"
    else:
        status = "constrained_or_unresolved"
    return {"angles": angles, "points": points, "residual": residual,
            "status": status, "iterations": iterations,
            "distance": distance, "length_reach": [minimum, maximum]}


def reconcile_contacts(requested_root, rotation, chains, contacts, previous=None):
    """Minimize root displacement subject to locked endpoints and angle bounds.

    If no feasible equality solution is found, return a bounded best-residual pose
    and explicitly report conflict. It is not a proof of infeasibility.
    """
    requested_root = np.asarray(requested_root, dtype=float)
    if not contacts:
        return requested_root, {}, {"status":"free", "max_residual":0.0, "root_correction":0.0}
    names = list(contacts)
    slices, lowers, uppers, cursor = {}, [-np.inf, -np.inf], [np.inf, np.inf], 2
    seed_angles = []
    for name in names:
        c = chains[name]
        n = len(c["lengths"])
        slices[name] = slice(cursor, cursor+n)
        cursor += n
        lim = np.radians(c["limits"])
        # SLSQP accepts fixed bounds, whereas least_squares does not. Reduce fixed
        # bounds by a tiny nonphysical numerical epsilon only in fallback solve.
        lowers.extend(lim[:,0]); uppers.extend(lim[:,1])
        origin = requested_root+rotate(c["anchor"], rotation)
        old = None if previous is None else previous.get(name)
        solution = solve_chain(origin, contacts[name]["point"], c, rotation, old)
        seed_angles.extend(solution["angles"])
    x0 = np.array([*requested_root, *seed_angles], dtype=float)
    lo, hi = np.array(lowers), np.array(uppers)
    def errors(x):
        values = []
        for name in names:
            c = chains[name]
            origin = x[:2]+rotate(c["anchor"], rotation)
            p = forward(origin, c["lengths"], x[slices[name]], rotation)[-1]
            values.extend(p-np.asarray(contacts[name]["point"]))
        return np.array(values)
    def objective(x):
        return float(np.sum((x[:2]-requested_root)**2) + 1e-9*np.sum((x[2:]-x0[2:])**2))
    result = minimize(objective, x0, method="SLSQP", bounds=list(zip(lo,hi)),
                      constraints={"type":"eq", "fun":errors},
                      options={"maxiter":160, "ftol":1e-12})
    x = result.x
    err = float(np.linalg.norm(errors(x).reshape(-1,2), axis=1).max())
    if err > CONTACT_TOLERANCE:
        # Resolve least attainable contact error; root preference is secondary.
        # Bounds are never relaxed in the returned pose.
        eps_hi = np.where(hi <= lo, lo+1e-12, hi)
        def fallback_objective(v):
            return np.r_[errors(v), 1e-7*(v[:2]-requested_root)]
        fallback = least_squares(fallback_objective, np.clip(x0, lo, eps_hi), bounds=(lo,eps_hi),
                                 max_nfev=500, ftol=1e-12, xtol=1e-12, gtol=1e-12)
        alt = np.clip(fallback.x,lo,hi)
        alt_err = float(np.linalg.norm(errors(alt).reshape(-1,2),axis=1).max())
        if alt_err < err:
            x, err = alt, alt_err
    q = {name: x[slices[name]].copy() for name in names}
    return x[:2].copy(), q, {"status":"locked" if err <= CONTACT_TOLERANCE else "contact_conflict",
            "max_residual":err, "root_correction":float(np.linalg.norm(x[:2]-requested_root)),
            "optimizer_success":bool(result.success)}

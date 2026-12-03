"""Three-dimensional real symmetric eigencluster experiment."""
import math
import numpy as np
from scipy.linalg import subspace_angles
from certificate import plane_certificate, verified_ratio


def acute(a, b):
    """Sign-independent angle, accurate even near zero."""
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a, b)), abs(a @ b)))


def plane_rotation(plane, degrees):
    i, j = {"12": (0, 1), "23": (1, 2), "13": (0, 2)}[plane]
    angle = math.radians(degrees)
    c, s = math.cos(angle), math.sin(angle)
    result = np.eye(3)
    result[i, i] = result[j, j] = c
    result[i, j], result[j, i] = -s, s
    return result


def coupling(strength, degrees):
    # Set the two axis-aligned controls exactly.
    v = 0.0 if degrees == 90 else strength * math.cos(math.radians(degrees))
    w = 0.0 if degrees == 0 else strength * math.sin(math.radians(degrees))
    return np.array([[0.0, v, 0.0], [v, 0.0, w], [0.0, w, 0.0]])


def measure(a, b, rtol=32*np.finfo(float).eps):
    # Operate in common binary units for minute matrices. Angles and bound
    # ratios are dimensionless; convert only reported dimensional quantities.
    peak = max(np.max(np.abs(a)), np.max(np.abs(b)))
    unit_exp = math.frexp(peak)[1] if 0 < peak < 1e-100 else 0
    if unit_exp:
        a = np.ldexp(a, -unit_exp)
        b = np.ldexp(b, -unit_exp)

    def units(x):
        return math.ldexp(float(x), unit_exp)

    # Keep the offset separate even when reconstructing absolute roots would
    # round away part of a gap. Both geometry and bounds use these eigenpairs.
    shift_a, shift_b = a[0,0], b[0,0]
    ac = a - np.eye(3)*shift_a
    bc = b - np.eye(3)*shift_b
    la,u = np.linalg.eigh(ac)
    lb,v = np.linalg.eigh(bc)
    offsets = shift_b-shift_a
    lb_in_a = lb + offsets
    ua, vb = u[:, :2], v[:, :2]
    tol_a, tol_b = rtol * max(abs(la + shift_a)), rtol * max(abs(lb + shift_b))
    ai, ao = np.diff(la)
    bi, bo = np.diff(lb)
    plane_ok = ao > tol_a and bo > tol_b
    axis1_ok = ai > tol_a and bi > tol_b
    axes_ok = plane_ok and axis1_ok
    ordered = [acute(ua[:, j], vb[:, j]) for j in range(2)]
    swapped = [acute(ua[:, j], vb[:, 1-j]) for j in range(2)]
    projector = np.linalg.norm(ua @ ua.T - vb @ vb.T, 2)
    theta = subspace_angles(ua, vb)[0]
    residual = ac @ vb - vb * lb_in_a[:2]
    residual_fro = math.hypot(*residual.flat)
    separation = la[2] - lb_in_a[1]

    # The Ritz pair uses A's restriction to V. Removing a common shift
    # before projection reduces cancellation and leaves the subspace intact.
    shifted = ac - la[0] * np.eye(3)
    av = shifted @ vb
    restriction = vb.T @ av
    restriction = (restriction + restriction.T) * .5
    ritz_residual = math.hypot(*(av - vb @ restriction).flat)
    ritz_sep = (la[2] - la[0]) - np.linalg.eigvalsh(restriction)[-1]
    ritz_ok = plane_ok and ritz_sep > tol_a
    raw_ok = plane_ok and separation > max(tol_a, tol_b)
    certificate = plane_certificate(a,b,u[:,-1],v[:,-1],ao,bo) if plane_ok else None
    raw = float(residual_fro / separation) if raw_ok else None
    ritz = float(ritz_residual / ritz_sep) if ritz_ok else None
    report = {
        "base_inner":units(ai), "base_outer":units(ao), "new_inner":units(bi), "new_outer":units(bo),
        "resolution_a":units(tol_a), "resolution_b":units(tol_b),
        "plane_resolved":bool(plane_ok), "axes_resolved":bool(axes_ok),
        "axis1_resolved":bool(axis1_ok), "axis2_resolved":bool(axes_ok),
        "axis1_deg":ordered[0] if axis1_ok else None, "axis2_deg":ordered[1] if axes_ok else None,
        "matched_max_deg":min(max(ordered),max(swapped)) if axes_ok else None,
        "matched_order":("21" if max(swapped)<max(ordered) else "12") if axes_ok else None,
        "plane_deg":math.degrees(theta) if plane_ok else None,
        "projector_norm":float(projector) if plane_ok else None,
        "identity_error":abs(float(projector)-math.sin(theta)) if plane_ok else None,
        "perturbation_norm":units(np.linalg.norm(b-a,2)),
        "solver_residual_a":units(np.linalg.norm(ac@u-u*la,2)),
        "solver_residual_b":units(np.linalg.norm(bc@v-v*lb,2)),
        "base_residual_fro":units(residual_fro),
        "separation":units(separation),
        "cross_ratio_estimate":raw, "certificate_sin_upper":certificate,
        "sin_bound":verified_ratio(raw,certificate),
        "ritz_residual_fro":units(ritz_residual), "ritz_separation":units(ritz_sep),
        "ritz_ratio_estimate":ritz, "ritz_sin_bound":verified_ratio(ritz,certificate),
        "weyl_isolated":bool(ao>2*np.linalg.norm(b-a,2) and plane_ok),
    }
    solution = {"spectrum_B":[units(x+shift_b) for x in lb],
                "spectrum_B_offset": units(shift_b), "spectrum_B_relative":[units(x) for x in lb],
                "projector_B":(vb@vb.T).tolist()}
    return report, solution


def metrics(a, b, rtol=32*np.finfo(float).eps):
    return measure(a,b,rtol)[0]

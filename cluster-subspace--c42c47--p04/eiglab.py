"""Three-dimensional real symmetric eigencluster experiment."""
import math
import numpy as np
from scipy.linalg import subspace_angles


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


def metrics(a, b, rtol=32*np.finfo(float).eps):
    la, u = np.linalg.eigh(a)
    lb, v = np.linalg.eigh(b)
    ua, vb = u[:, :2], v[:, :2]
    tol_a, tol_b = rtol * max(abs(la)), rtol * max(abs(lb))
    ai, ao = np.diff(la)
    bi, bo = np.diff(lb)
    plane_ok = ao > tol_a and bo > tol_b
    axes_ok = plane_ok and ai > tol_a and bi > tol_b
    ordered = [acute(ua[:, j], vb[:, j]) for j in range(2)]
    swapped = [acute(ua[:, j], vb[:, 1-j]) for j in range(2)]
    projector = np.linalg.norm(ua @ ua.T - vb @ vb.T, 2)
    theta = subspace_angles(ua, vb)[0]
    residual = a @ vb - vb * lb[:2]
    separation = la[2] - lb[1]
    return {
        "base_inner":float(ai), "base_outer":float(ao), "new_inner":float(bi), "new_outer":float(bo),
        "resolution_a":float(tol_a), "resolution_b":float(tol_b),
        "plane_resolved":bool(plane_ok), "axes_resolved":bool(axes_ok),
        "axis1_deg":ordered[0] if axes_ok else None, "axis2_deg":ordered[1] if axes_ok else None,
        "matched_max_deg":min(max(ordered),max(swapped)) if axes_ok else None,
        "matched_order":("21" if max(swapped)<max(ordered) else "12") if axes_ok else None,
        "plane_deg":math.degrees(theta) if plane_ok else None,
        "projector_norm":float(projector) if plane_ok else None,
        "identity_error":abs(float(projector)-math.sin(theta)) if plane_ok else None,
        "perturbation_norm":float(np.linalg.norm(b-a,2)),
        "solver_residual_a":float(np.linalg.norm(a@u-u*la,2)),
        "solver_residual_b":float(np.linalg.norm(b@v-v*lb,2)),
        "base_residual_fro":float(np.linalg.norm(residual,"fro")),
        "separation":float(separation),
        "sin_bound":float(np.linalg.norm(residual,"fro") / separation) if plane_ok and separation>0 else None,
        "weyl_isolated":bool(ao>2*np.linalg.norm(b-a,2) and plane_ok),
    }

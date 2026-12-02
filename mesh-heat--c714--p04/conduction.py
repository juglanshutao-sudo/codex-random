"""Conservative cell-centred finite volume discretization of a plane wall."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from math import fsum, inf, isfinite, nextafter
import re


def number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("expected a finite number")
    return float(value)


def increasing(points):
    return all(x < y for x, y in zip(points, points[1:]))


@dataclass(frozen=True)
class Wall:
    name: str
    ends: tuple
    k: tuple
    edges: tuple
    left: float
    right: float
    refinements: int
    mesh_policy: str

    @classmethod
    def from_record(cls, spec):
        if not isinstance(spec, dict):
            raise ValueError("expected a case object")
        name = spec["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
            raise ValueError("name must contain 1–64 letters, digits, hyphens or underscores")
        ends, k = [], []
        for end, value in spec["layers"]:
            ends.append(number(end))
            k.append(number(value))
        if not k or min(k) <= 0 or not increasing([0, *ends]):
            raise ValueError(f"{name}: supply increasing layer ends and positive conductivities")
        edges = tuple(number(x) for x in spec["faces"])
        if len(edges) < 2 or edges[0] != 0 or edges[-1] != ends[-1] or not increasing(edges):
            raise ValueError(f"{name}: faces must strictly increase from zero to the final layer end")
        left, right = map(number, spec["temperatures"])
        levels = spec["refinements"]
        if type(levels) is not int or not 0 <= levels <= 15 or (len(edges)-1) * 2**levels > 65536:
            raise ValueError(f"{name}: use 0–15 refinements and at most 65536 cells")
        policy = spec.get("mesh_policy", "as-given")
        if policy not in ("as-given", "fit-interfaces"):
            raise ValueError(f"{name}: mesh_policy must be as-given or fit-interfaces")
        return cls(name, tuple(ends), tuple(k), edges, left, right, levels, policy)

    def resistance(self, x):
        start = 0.
        parts = []
        for end, k in zip(self.ends, self.k):
            parts.append((min(x, end) - start) / k)
            if x <= end:
                break
            start = end
        return fsum(parts)

    def meshes(self):
        edges = self.edges
        for level in range(self.refinements + 1):
            if self.mesh_policy == "fit-interfaces":
                fitted = sorted(set(edges).union(self.ends[:-1]))
                if len(fitted) - 1 > 65536:
                    raise ValueError("fitting interfaces exceeds the 65536-cell limit")
                yield level, tuple(fitted)
            else:
                yield level, edges
            if level < self.refinements:
                split = []
                for a, b in zip(edges, edges[1:]):
                    midpoint = a + (b - a) * 0.5
                    if self.mesh_policy == "fit-interfaces":
                        # Keep a declared physical interface when arithmetic puts the
                        # generated midpoint one representable step to either side.
                        index = bisect_left(self.ends, nextafter(midpoint, -inf))
                        if index < len(self.ends):
                            face = self.ends[index]
                            if a < face < b and face <= nextafter(midpoint, inf):
                                midpoint = face
                    split.extend((a, midpoint))
                edges = (*split, edges[-1])


def tridiagonal(g, left, right):
    """Solve the conservative temperature equations with Thomas elimination."""
    n = len(g) - 1
    diag = [a + b for a, b in zip(g, g[1:])]
    rhs = [0.] * n
    rhs[0] += g[0] * left
    rhs[-1] += g[-1] * right
    for i in range(1, n):
        ratio = g[i] / diag[i - 1]
        diag[i] -= ratio * g[i]
        rhs[i] += ratio * rhs[i - 1]
    temp = [0.] * n
    temp[-1] = rhs[-1] / diag[-1]
    for i in range(n - 2, -1, -1):
        temp[i] = (rhs[i] + g[i + 1] * temp[i + 1]) / diag[i]
    return temp


def run(wall, edges, method):
    if method not in ('harmonic', 'arithmetic'):
        raise ValueError("unknown interpolation method")
    centres = [a + (b-a) / 2 for a, b in zip(edges, edges[1:])]
    if not all(a < x < b for a, x, b in zip(edges, centres, edges[1:])):
        raise ValueError("a cell is too narrow to resolve numerically")
    labels = [bisect_right(wall.ends, x) for x in centres]
    material = [wall.k[label] for label in labels]
    g = [material[0] / (centres[0] - edges[0])]
    for i, face in enumerate(edges[1:-1]):
        dl, dr = face - centres[i], centres[i+1] - face
        kl, kr = material[i:i+2]
        if method == 'harmonic':
            g.append(1 / (dl / kl + dr / kr))
        else:
            # Pointwise linear interpolation of conductivity at the face.
            k_face = (dr * kl + dl * kr) / (dl + dr)
            g.append(k_face / (dl + dr))
    g.append(material[-1] / (edges[-1] - centres[-1]))
    delta = wall.left - wall.right
    # Solve for excess temperature above the right boundary to remove a large offset.
    excess = tridiagonal(g, delta, 0.)
    temp = [wall.right + value for value in excess]
    flux = [a * (b-c) for a, b, c in zip(g, [delta, *excess], [*excess, 0.])]
    q = delta / wall.resistance(wall.ends[-1])
    mesh_r = fsum((b-a)/k for a,b,k in zip(edges, edges[1:], material))
    mesh_q = delta / mesh_r
    reference_excess = [delta - q * wall.resistance(x) for x in centres]
    ref = [wall.right + value for value in reference_excess]
    err = flux[0] - q
    imbalance = max(abs(a-b) for a,b in zip(flux,flux[1:]))
    if not all(isfinite(x) for group in (g, temp, flux, ref, [q, mesh_q, err, imbalance]) for x in group):
        raise ValueError("input exceeds the floating-point range")
    row = dict(cells=len(centres), h_max=max(b-a for a,b in zip(edges,edges[1:])),
               q_reference=q, q_left=flux[0], q_right=flux[-1], flux_error=err,
               abs_flux_error=abs(err), rel_flux_error=abs(err/q) if q else None,
               centre_error_K=max(abs(a-b) for a,b in zip(excess,reference_excess)),
               max_balance=imbalance, scaled_balance=imbalance / max(1,abs(q)))
    row.update(missed_layers=len(wall.k)-len(set(labels)), q_mesh_material=mesh_q,
               material_flux_error=mesh_q-q, face_rule_flux_error=flux[0]-mesh_q)
    return row, zip(centres,material,temp,ref), zip(edges,g,flux)

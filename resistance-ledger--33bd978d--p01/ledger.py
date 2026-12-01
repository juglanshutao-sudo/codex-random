"""Cell-centred 1-D heat conduction with an independent layered-wall oracle."""
from bisect import bisect_right
from dataclasses import dataclass
from itertools import pairwise
from math import fsum, isfinite

METHODS = ("harmonic", "arithmetic", "unweighted", "segments")


@dataclass(frozen=True)
class Case:
    name: str
    cells: tuple             # Cell edges
    layers: tuple            # Physical layer edges
    conductivity: tuple      # One k per physical layer
    boundary: tuple          # Left/right Dirichlet temperatures

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be nonempty text")
        for key in ("cells", "layers", "conductivity", "boundary"):
            values = getattr(self, key)
            if not isinstance(values, (tuple, list)) or not all(
                type(x) in (int, float) and isfinite(x) for x in values
            ):
                raise ValueError(f"{key} must be a list of finite real numbers")
            object.__setattr__(self, key, tuple(values))
        for edges in (self.cells, self.layers):
            if len(edges) < 2 or edges[0] != 0 or edges[-1] != 1:
                raise ValueError("mesh and material edges must span [0, 1]")
            if any(a >= b for a, b in pairwise(edges)):
                raise ValueError("edge coordinates must increase strictly")
        if len(self.conductivity) != len(self.layers)-1 or min(self.conductivity) <= 0:
            raise ValueError("each material interval needs one positive conductivity")
        if len(self.boundary) != 2 or self.boundary[0] == self.boundary[1]:
            raise ValueError("flux-ratio experiments need two unequal end temperatures")

    @property
    def centers(self):
        return tuple((a+b)/2 for a, b in pairwise(self.cells))

    @property
    def aligned(self):
        return set(self.layers).issubset(self.cells)


def physical_solution(case):
    """Continuous profile evaluated in its own physical layers."""
    prefix = [0.0]
    for (a, b), k in zip(pairwise(case.layers), case.conductivity):
        prefix.append(prefix[-1] + (b-a)/k)
    left, right = case.boundary
    q = (left-right)/prefix[-1]
    temps = []
    for x in case.centers:
        j = bisect_right(case.layers, x)-1
        resistance_to_center = prefix[j] + (x-case.layers[j])/case.conductivity[j]
        temps.append(left-q*resistance_to_center)
    return q, temps


def face_resistances(case, method):
    if method not in METHODS:
        raise ValueError(f"unknown face law: {method}")
    points = (0, *case.centers, 1)
    if method == "segments":
        # Intersect each control-point interval with the physical layers.
        return [fsum(max(0, min(v, b)-max(u, a))/k
                     for (a, b), k in zip(pairwise(case.layers), case.conductivity))
                for u, v in pairwise(points)], []
    tags = [case.conductivity[bisect_right(case.layers, x)-1] for x in case.centers]
    result = [case.centers[0]/tags[0]]
    deficits = []
    for i, (kl, kr) in enumerate(pairwise(tags), start=1):
        a = case.cells[i] - points[i]
        b = points[i+1] - case.cells[i]
        if method == "harmonic":
            value = a/kl + b/kr
        elif method == "arithmetic":
            scale = max(kl, kr)
            left_scaled, right_scaled = kl/scale, kr/scale
            weighted = a*left_scaled+b*right_scaled
            value = ((a+b)/weighted)*(a+b)/scale
            # Factor out the larger k before evaluating the square and product.
            deficits.append((a*b/weighted)*(left_scaled-right_scaled)**2/min(kl, kr))
        else:
            value = .5*(a+b)*(1/kl+1/kr)
        result.append(value)
    result.append((1-case.centers[-1])/tags[-1])
    return result, deficits


def solve_balances(resistances, boundary):
    """Solve tridiagonal FV balances for a unit drop, then rescale."""
    g = [1/r for r in resistances]
    diagonal = [a+b for a, b in pairwise(g)]
    rhs = [0.0]*len(diagonal)
    rhs[0] = g[0]
    for i in range(1, len(diagonal)):
        multiplier = -g[i]/diagonal[i-1]
        diagonal[i] += multiplier*g[i]
        rhs[i] -= multiplier*rhs[i-1]
    theta = [rhs[-1]/diagonal[-1]]
    for i in range(len(diagonal)-2, -1, -1):
        theta.append((rhs[i]+g[i+1]*theta[-1])/diagonal[i])
    theta.reverse()
    left, right = boundary
    delta = left-right
    fluxes = [(u-v)*delta*c for (u, v), c in zip(pairwise([1, *theta, 0]), g)]
    return [right+delta*t for t in theta], fluxes


@dataclass
class Result:
    row: dict
    temperatures: list
    fluxes: list
    resistances: list
    deficits: list


def analyze(case, method):
    q_star, t_star = physical_solution(case)
    rs, deficits = face_resistances(case, method)
    temps, fluxes = solve_balances(rs, case.boundary)
    q_mean = fsum(fluxes)/len(fluxes)
    drop = abs(case.boundary[0]-case.boundary[1])
    ratio = q_mean/q_star
    network_flux = (case.boundary[0]-case.boundary[1])/fsum(rs)
    recovery_discrepancy = max(abs(q-network_flux) for q in fluxes)/abs(network_flux)
    prediction = None
    if method == "arithmetic" and case.aligned:
        loss = fsum(deficits)
        prediction = loss/(drop/abs(q_star)-loss)
    row = dict(case=case.name, cells=len(temps), aligned=case.aligned, law=method,
               oracle_flux=q_star, mean_flux=q_mean, flux_ratio=ratio, network_flux=network_flux,
               recovery_discrepancy=recovery_discrepancy,
               recovery_warning=recovery_discrepancy > 1e-8,
               relative_flux_error=abs(ratio-1),
               flux_spread=(max(fluxes)-min(fluxes))/abs(q_star),
               center_error=max(abs(t-s) for t,s in zip(temps, t_star))/drop,
               predicted_excess=prediction)
    return Result(row, temps, fluxes, rs, deficits)

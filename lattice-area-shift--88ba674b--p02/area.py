"""Area estimators on the unit square. All coordinates are dimensionless."""
import hashlib
import json
import math
from dataclasses import asdict, dataclass

import numpy as np

METHODS = ('iid', 'lattice', 'stratified')


@dataclass(frozen=True)
class Case:
    m: int
    shape: str
    width: float
    height: float
    angle: float = 0.0

    def __post_init__(self):
        if self.shape not in ('rect', 'disk') or not 1 <= self.m <= 256:
            raise ValueError('shape must be rect or disk, grid size must be 1..256')
        if not (0 < self.width <= 1 and 0 < self.height <= 1 and math.isfinite(self.angle)):
            raise ValueError('dimensions must be within (0, 1] and angle must be finite')
        if self.shape == 'disk' and (self.width != self.height or self.angle != 0):
            raise ValueError('a disk takes one diameter and angle 0')
        c, s = map(abs, self.cs)
        if max(c*self.width + s*self.height, s*self.width + c*self.height) > 1:
            raise ValueError('rotated shape extends outside the unit square')

    @property
    def cs(self):
        a = self.angle % 360
        if a % 90 == 0:
            return [(1, 0), (0, 1), (-1, 0), (0, -1)][int(a // 90)]
        return math.cos(math.radians(a)), math.sin(math.radians(a))

    @property
    def area(self):
        return math.pi * (self.width / 2)**2 if self.shape == 'disk' else self.width * self.height

    def contains(self, points):
        x, y = points[..., 0] - 0.5, points[..., 1] - 0.5
        if self.shape == 'disk':
            return x*x + y*y <= (self.width/2)**2
        c, s = self.cs
        u, v = c*x + s*y, c*y - s*x
        return (-self.width/2 <= u) & (u < self.width/2) & (-self.height/2 <= v) & (v < self.height/2)


def study_cases():
    cases = []
    for m in (16, 32):
        cases.extend(Case(m, 'rect', 0.5, 1/(4*m), a) for a in (0., 30.))
        cases.append(Case(m, 'disk', 0.36, 0.36))
    return cases


def rng_for(case, method, seed):
    identifier = json.dumps([asdict(case), method], sort_keys=True).encode('ascii')
    key = int.from_bytes(hashlib.sha256(identifier).digest()[:16], 'big')
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, key])))


def sample(case, method, repeats, seed):
    rng = rng_for(case, method, seed)
    n = case.m**2
    cell = np.stack(np.unravel_index(np.arange(n), (case.m, case.m)), axis=-1)
    chunks = []
    chunk_size = max(1, 65536 // n)
    for start in range(0, repeats, chunk_size):
        size = min(chunk_size, repeats-start)
        if method == 'iid':
            points = rng.random((size, n, 2))
        else:
            per_rep = 1 if method == 'lattice' else n
            points = (cell + rng.random((size, per_rep, 2))) / case.m
        chunks.append(np.count_nonzero(case.contains(points), axis=1))
    return np.concatenate(chunks)


def disk_lattice_variance(case):
    """E[K(K-1)] from the area of overlap with every translated disk."""
    r = case.width / 2
    m = case.m
    reach = math.ceil(2*r*m)
    overlaps = []
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            d = math.hypot(i, j) / m
            if 0 < d < 2*r:
                overlaps.append(2*r*r*math.acos(d/(2*r)) - 0.5*d*math.sqrt(4*r*r-d*d))
    expected = m*m*case.area
    var_k = math.fsum(overlaps)*m*m + expected - expected**2
    return var_k / m**4


def summarize(case, samples):
    rows = []
    n = case.m**2
    iid = samples['iid']/n
    iid_var = float(iid.var(ddof=1))
    for method in METHODS:
        k = samples[method]
        estimates = k/n
        variance = float(estimates.var(ddof=1))
        ratio = variance/iid_var if iid_var else None
        low = high = None
        if method == 'iid' and iid_var:
            low = high = 1.0
        elif ratio and len(k) >= 512:
            per_block = len(k) // 32
            end = 32 * per_block
            v = estimates[:end].reshape(32, per_block).var(axis=1, ddof=1)
            ref = iid[:end].reshape(32, per_block).var(axis=1, ddof=1)
            if np.all(v > 0) and np.all(ref > 0):
                half = 1.96*np.log(v/ref).std(ddof=1)/math.sqrt(32)
                low, high = ratio*math.exp(-half), ratio*math.exp(half)
        rows.append(dict(method=method, area=case.area, mean=estimates.mean(),
                         bias=estimates.mean()-case.area, variance=variance,
                         rmse=np.sqrt(np.mean((estimates-case.area)**2)),
                         zero_count=int(np.count_nonzero(k == 0)), repeats=len(k),
                         ratio=ratio, lower95=low, upper95=high))
    return rows

"""Integer lattice dynamics and coarse observations. Coordinates are column vectors."""
from collections import Counter
from dataclasses import dataclass
from math import gcd, lcm, log2

CAT = (1, 1, 1, 2)
SHEAR = (1, 1, 0, 1)
IDENTITY = (1, 0, 0, 1)
MATRICES = {"cat": CAT, "shear": SHEAR, "identity": IDENTITY}
EPSILON = 1e-12


@dataclass(frozen=True)
class Setup:
    n: int
    matrix: tuple
    bins: int
    block: tuple

    def validate(self):
        if not 2 <= self.n <= 512:
            raise ValueError("enumeration requires 2 <= N <= 512")
        if self.bins < 1 or self.n % self.bins:
            raise ValueError("bins per axis must be a positive divisor of N")
        a, b, c, d = self.matrix
        if gcd(a*d - b*c, self.n) != 1:
            raise ValueError("determinant and N must be coprime for a permutation")
        x, y, w, h = self.block
        if min(x, y) < 0 or min(w, h) < 1 or x+w > self.n or y+h > self.n:
            raise ValueError("block must be a nonempty rectangle within [0,N)^2")


def permutation(setup):
    n = setup.n
    a, b, c, d = setup.matrix
    return [((a*x+b*y) % n) + n*((c*x+d*y) % n)
            for y in range(n) for x in range(n)]


def orbit_spectrum(images):
    seen = bytearray(len(images))
    cycles = Counter()
    for start in range(len(images)):
        if seen[start]:
            continue
        at = start
        length = 0
        while not seen[at]:
            seen[at] = 1
            length += 1
            at = images[at]
        if at != start:
            raise ValueError("forward trace merged into another orbit")
        cycles[length] += 1
    return dict(sorted(cycles.items()))


def observe(setup):
    setup.validate()
    n, bins = setup.n, setup.bins
    images = permutation(setup)
    spectrum = orbit_spectrum(images)
    order = lcm(*spectrum)
    x, y, w, h = setup.block
    mass = w*h
    last = max(8, order)
    if (last+1)*mass > 30_000_000 or (last+1)*bins**2 > 2_000_000:
        raise ValueError("trace exceeds 30M point-steps or 2M bin counts")
    start = [xx+n*yy for yy in range(y, y+h) for xx in range(x, x+w)]
    members = set(start)
    cell = [xx*bins//n + bins*(yy*bins//n) for yy in range(n) for xx in range(n)]
    current = start
    rows = []
    first_return = None
    for step in range(last+1):
        counts = [0] * (bins*bins)
        overlap = 0
        for point in current:
            counts[cell[point]] += 1
            overlap += point in members
        if overlap == mass and step and first_return is None:
            first_return = step
        entropy = -sum((k/mass)*log2(k/mass) for k in counts if k)
        rows.append((step, counts, overlap, max(0.0, entropy)))
        current = [images[i] for i in current]
    if sum(k*v for k, v in spectrum.items()) != n*n or rows[order][2] != mass:
        raise ArithmeticError("period census or support recurrence failed")
    first_eight = rows[:9]
    peak_row = max(first_eight, key=lambda row: row[3])
    threshold = 0.85 * log2(bins*bins)
    return {
        "N": n, "matrix": list(setup.matrix), "bins": bins, "block": list(setup.block),
        "mass": mass, "order": order, "spectrum": spectrum, "support_return": first_return,
        "early_peak_bit": peak_row[3], "early_peak_t": peak_row[0],
        "first_threshold_t": next((t for t, _, _, h in rows[1:9] if h+EPSILON >= threshold), None),
        "fine_entropy_bit": log2(mass)
    }, rows

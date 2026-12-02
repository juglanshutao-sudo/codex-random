"""Parallel-view projection on a plane. Lengths are physical millimetres."""
from dataclasses import dataclass
from math import floor, isfinite

from plate_quality import add_controls, compare_controls


@dataclass(frozen=True)
class Geometry:
    dpi: float = 120
    eye_mm: float = 63
    view_mm: float = 400
    near_mm: float = 115
    far_mm: float = 250

    def __post_init__(self):
        if not all(isfinite(n) and n > 0 for n in vars(self).values()):
            raise ValueError("印刷与观察参数必须是有限正数")
        if self.near_mm >= self.far_mm:
            raise ValueError("近景的纸后距离必须小于远景")
        if not 12 <= self.dpi <= 2400:
            raise ValueError("DPI 必须介于 12 到 2400")
        if self.separation(1) < 3 or self.separation(0) <= self.separation(1):
            raise ValueError("视差像素分辨率不足，请提高 DPI 或拉大景深")

    def separation(self, gray):
        z = self.far_mm * (1-gray) + self.near_mm * gray
        # Compute the depth ratio first to avoid multiplying long distances.
        mm = self.eye_mm * (z / (self.view_mm + z))
        px = mm * self.dpi / 25.4
        if not isfinite(px):
            raise ValueError("视差过大")
        return floor(px + 0.5)

    def table(self, maximum):
        return [self.separation(n/maximum) for n in range(maximum+1)]


def row_pairs(separations, y):
    """Return pairs visible in both eyes, hidden in-frame centers, clipped count.

    The closest competing surface wins ties at the same projected pixel.
    Coordinates outside the paper still participate as potential blockers.
    """
    width = len(separations)
    left = [x - (s + (y & 1)) // 2 for x, s in enumerate(separations)]
    right = [a + s for a, s in zip(left, separations)]
    blocked = set()
    frontier = -float('inf')
    for x, a in enumerate(left):
        if a <= frontier:
            blocked.add(x)
        frontier = max(a, frontier)
    frontier = float('inf')
    for x in range(width-1, -1, -1):
        if right[x] >= frontier:
            blocked.add(x)
        frontier = min(right[x], frontier)
    clipped = 0
    pairs = []
    for x, (a, b) in enumerate(zip(left, right)):
        if a < 0 or b >= width:
            clipped += 1
            blocked.discard(x)
        elif x not in blocked:
            pairs.append((a, b))
    return pairs, blocked, clipped


def weave(width, pairs, rng, colors):
    # Each eye's visible coordinates increase strictly. Thus each right pixel
    # has at most one predecessor; directed chains are the equality classes.
    previous = [-1] * width
    for a, b in pairs:
        previous[b] = a
    dots = bytearray(width)
    for i, origin in enumerate(previous):
        dots[i] = dots[origin] if origin >= 0 else rng.randrange(colors)
    return dots


def evaluate(dots, pairs):
    """Count equal colors for expected shifts and a one-pixel detuned control."""
    matches = controls = ncontrols = 0
    for a, b in pairs:
        matches += dots[a] == dots[b]
        if b + 1 < len(dots):
            ncontrols += 1
            controls += dots[a] == dots[b+1]
    return matches, controls, ncontrols


def process(depth, geometry, pixels=None, rng=None, colors=0):
    if depth.width < geometry.separation(0) * 2 + 2:
        raise ValueError("画幅太窄，须容纳至少两个远景周期；请降低 DPI 或放宽深度图")
    lookup = geometry.table(depth.maximum)
    totals = dict(visible_pairs=0, hidden_centers=0, clipped_centers=0,
                  matching_pairs=0, control_matches=0, control_pairs=0)
    shifts = set()
    counts = {}
    near, far = lookup[-1], lookup[0]
    stride = max(1, (depth.width * depth.height + 119999) // 120000)
    output = bytearray()
    for y in range(depth.height):
        start = y * depth.width
        s = [lookup[v] for v in depth.samples[start:start + depth.width]]
        pairs, hidden, clipped = row_pairs(s, y)
        shifts.update(b-a for a, b in pairs)
        if pixels is None:
            row = weave(depth.width, pairs, rng, colors)
            output.extend(row)
        else:
            row = pixels[start:start + depth.width]
        add_controls(counts, row, pairs, y, stride, near, far)
        m, cm, cn = evaluate(row, pairs)
        totals['visible_pairs'] += len(pairs)
        totals['hidden_centers'] += len(hidden)
        totals['clipped_centers'] += clipped
        totals['matching_pairs'] += m
        totals['control_matches'] += cm
        totals['control_pairs'] += cn
    n, nc = totals['visible_pairs'], totals['control_pairs']
    totals.update(actual_shifts_px=sorted(shifts),
                  agreement=round(totals['matching_pairs']/n, 6) if n else None,
                  control_agreement=round(totals['control_matches']/nc, 6) if nc else None,
                  passed=bool(n and nc and totals['matching_pairs']==n and totals['control_matches'] < 0.9*nc))
    rivals = compare_controls(counts)
    ambiguous = [r['shift_px'] for r in rivals if r['matches'] >= 0.98*r['samples']]
    if n and totals['matching_pairs'] != n:
        status = 'mismatch'
    elif not rivals or not n or not nc:
        status = 'insufficient'
    elif ambiguous or not totals['passed']:
        status = 'ambiguous'
    else:
        status = 'consistent'
    totals.update(status=status, passed=status=='consistent', rival_tests=rivals,
                  ambiguous_shifts_px=ambiguous,
                  untested_shifts_px=sorted(shifts-{r['shift_px'] for r in rivals}))
    return output, totals

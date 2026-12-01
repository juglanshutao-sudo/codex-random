"""Localize quadrature errors on the clipped interval using rational parameter lengths."""
from fractions import Fraction


def audit_bins(grid, ray, chords, count):
    if not chords:
        return []
    step = (chords[-1].stop - chords[0].start) / count
    cursor = 0
    rows = []
    for index in range(count):
        left = chords[0].start + index * step
        right = left + step
        middle = (left + right) / 2
        # The grid always takes floor at the sample point, including when a
        # negative-going ray's midpoint lies exactly on a voxel face.
        cell = tuple((p + middle * d - o) // h for p, d, o, h in
                     zip(ray.start, ray.direction, grid.origin, grid.spacing))
        estimate = step * grid.value(cell)
        true_weight = Fraction(0)
        while cursor < len(chords):
            chord = chords[cursor]
            overlap = min(right, chord.stop) - max(left, chord.start)
            true_weight += overlap * grid.value(chord.cell)
            if chord.stop > right:
                break
            cursor += 1
            if chord.stop == right:
                break
        delta = estimate - true_weight
        rows.append(dict(bin=index, cell=cell, interval=[str(left), str(right)],
                         estimated_weight=str(estimate), exact_weight=str(true_weight),
                         signed_error_weight=str(delta)))
    return rows


def variation_bound(grid, ray, chords, count):
    """Midpoint error bound in exact parameter weights and squared physical units."""
    variation = Fraction(0)
    isolated = 0
    for before, after in zip(chords, chords[1:]):
        t = after.start
        cell = tuple((p + t * d - o) // h for p, d, o, h in
                     zip(ray.start, ray.direction, grid.origin, grid.spacing))
        left, at, right = (grid.value(c) for c in (before.cell, cell, after.cell))
        variation += abs(at - left) + abs(right - at)
        isolated += at < min(left, right) or at > max(left, right)
    width = chords[-1].stop - chords[0].start if chords else 0
    bound = width * variation / (2 * count)
    squared = bound**2 * sum(d*d for d in ray.direction)
    return dict(total_variation=str(variation), isolated_extrema=isolated,
                max_error_weight=str(bound), squared_physical_bound=str(squared),
                physical_bound=ray.length(bound))

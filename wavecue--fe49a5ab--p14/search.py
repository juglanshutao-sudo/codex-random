"""Euclidean nearest-neighbour search over channelwise boundary predictions."""
import math

import numpy as np
from scipy.spatial import cKDTree


def bounds(pair, n):
    lo, hi = pair
    if not (0 <= lo <= hi <= n):
        raise ValueError(f'candidate boundaries must lie in 0..{n}, inclusive')
    return lo, hi


def active(samples, centers, span, is_start, floor):
    # Center each window on its first sample. Sub-LSB-scale variance near a
    # large DC bias otherwise disappears in E[x²] - E[x]².
    left = centers if is_start else centers - span
    windows = np.lib.stride_tricks.sliding_window_view(samples, span, axis=0)
    keep = np.zeros(len(centers), dtype=bool)
    batch = max(1, 250_000 // (samples.shape[1] * span))
    for first in range(0, len(centers), batch):
        selected = windows[left[first:first+batch]]
        shifted = selected - selected[:, :, :1]
        keep[first:first+batch] = shifted.var(axis=2).mean(axis=1) > floor**2
    return centers[keep]


def descriptors(s, cuts, head, offsets):
    if head:
        slope = s[cuts+1] - s[cuts]
        level = s[cuts] - slope/2
    else:
        slope = s[cuts-1] - s[cuts-2]
        level = s[cuts-1] + slope/2
    # Context collectively has the same squared-error weight as the level term.
    terms = [level, slope]
    if offsets:
        norm = math.sqrt(len(offsets))
        terms.extend(s[cuts+off] / norm for off in offsets)
    return np.concatenate(terms, axis=1)


def window_sums(values, length):
    total = np.concatenate(([0.], np.cumsum(values)))
    return np.maximum(0., total[length:] - total[:-length])


def select_overlap(s, starts, ends, fade):
    """Scan candidate diagonals and reuse overlapping waveform-error sums.

    At lag d, both windows advance together. Squared amplitude and slope
    mismatches of all frame pairs on this diagonal are computed just once.
    """
    a0, a1 = int(starts[0]), int(starts[-1])
    b0, b1 = int(ends[0]), int(ends[-1])
    valid_a = np.zeros(a1-a0+1, dtype=bool)
    valid_b = np.zeros(b1-b0+1, dtype=bool)
    valid_a[starts-a0] = True
    valid_b[ends-b0] = True
    best = (math.inf, 0, 0)
    for separation in range(b0-a1, b1-a0+1):
        first = max(a0, b0-separation)
        last = min(a1, b1-separation)
        cuts = np.arange(first, last+1)
        valid = valid_a[cuts-a0] & valid_b[cuts+separation-b0]
        if not valid.any():
            continue
        tail = first + separation - fade
        count = last-first+fade
        delta = s[first:first+count] - s[tail:tail+count]
        slopes = np.diff(delta, axis=0)
        level_cost = window_sums(np.einsum('ij,ij->i', delta, delta), fade)/fade
        slope_cost = window_sums(np.einsum('ij,ij->i', slopes, slopes), fade-1)/(fade-1)
        costs = np.where(valid, level_cost+slope_cost, np.inf)
        k = int(np.argmin(costs))
        a = first+k
        best = min(best, (float(costs[k]), a, a+separation))
    cost, a, b = best
    return a, b, math.sqrt(cost/s.shape[1])


def select(audio, start, end, fade=0, floor_db=-72):
    s = audio.samples.astype(np.float64)/audio.scale
    n = len(s)
    lo, hi = bounds(start, n)
    left, right = bounds(end, n)
    if not math.isfinite(floor_db) or not -200 <= floor_db <= 0:
        raise ValueError('activity floor must be between -200 and 0 dBFS')
    if fade < 0 or fade == 1:
        raise ValueError('crossfade must be zero or at least two frames')
    if left-hi < max(4, 2*fade):
        raise ValueError('windows need at least four frames between them and room for twice the crossfade')
    span = min(64, left-hi)
    a = active(s, np.arange(lo,hi+1), span, True, 10**(floor_db/20))
    b = active(s, np.arange(left,right+1), span, False, 10**(floor_db/20))
    if not len(a) or not len(b):
        raise ValueError('no active boundary in a requested window; inspect the windows or lower --floor-db')
    common = dict(active_starts=len(a), active_ends=len(b), activity_span=span)
    if fade:
        first, last, score = select_overlap(s, a, b, fade)
        return first, last, dict(**common, objective='overlap-waveform-and-slope-rms',
                                 score=score, context_offsets=[])
    offsets = [o for o in (-24,-12,-6,-3,2,5,11,23) if lo+o >= 0 and right+o < n]
    h = descriptors(s, a, True, offsets)
    t = descriptors(s, b, False, offsets)
    tree = cKDTree(t)
    distances, _ = tree.query(h, k=1)
    i = int(distances.argmin())
    # Resolve duplicate descriptors deterministically by source order.
    radius = distances[i] + 16*np.finfo(float).eps*max(1., distances[i])
    options = sorted(tree.query_ball_point(h[i], radius))
    if not options:
        raise ValueError('no finite seam match')
    j = min(options, key=lambda k: float(np.sum((h[i]-t[k])**2)))
    score = float(np.linalg.norm(h[i]-t[j])/math.sqrt(audio.channels))
    return int(a[i]), int(b[j]), dict(**common, objective='dry-boundary-tangent-and-context',
                                      score=score, context_offsets=offsets)


def render(audio, a, b, fade):
    from pcm import Audio
    src = audio.samples
    if not fade:
        return Audio(audio.rate, audio.width, src[a:b])
    # Output starts at a+fade. At the wrap the blend ends on original a+fade-1.
    weight = np.linspace(0., 1., fade)[:,None]
    mix = np.rint((1-weight)*src[b-fade:b] + weight*src[a:a+fade]).astype(src.dtype)
    return Audio(audio.rate, audio.width, np.concatenate((src[a+fade:b-fade], mix)))


def seam(samples):
    v = samples.astype(np.float64)
    jump = v[0]-v[-1]
    incoming, outgoing = v[-1]-v[-2], v[1]-v[0]
    return dict(jump_lsb=jump.astype(np.int64).tolist(),
                slope_change_lsb=(outgoing-incoming).astype(np.int64).tolist(),
                tangent_residual_lsb=(jump-(incoming+outgoing)/2).tolist())

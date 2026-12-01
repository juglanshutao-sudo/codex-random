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
    # Compute chunk-local AC energy. A quiet channel may coexist with a live channel.
    left = centers if is_start else centers - span
    chunk = samples[left[0]:left[-1]+span]
    sums = np.vstack([np.zeros(samples.shape[1]), chunk.cumsum(axis=0)])
    powers = np.vstack([np.zeros(samples.shape[1]), (chunk**2).cumsum(axis=0)])
    means = (sums[span:]-sums[:-span])/span
    var = np.maximum((powers[span:]-powers[:-span])/span - means**2, 0.)
    return centers[var.mean(axis=1) > floor**2]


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
    return int(a[i]), int(b[j]), dict(score=score, active_starts=len(a), active_ends=len(b),
                                      activity_span=span, context_offsets=offsets)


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

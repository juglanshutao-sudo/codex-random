"""Plane single-bounce reflection and adjacent-forward-ray envelopes."""
import numpy as np


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.divide(v, length, out=np.full_like(v, np.nan, dtype=float), where=length > 1e-12)


def mirror(t, spec):
    """Elliptically scaled polar Fourier aperture. All angles in radians here."""
    r = np.ones_like(t)
    dr = np.zeros_like(t)
    for order, amplitude, phase in spec['modes']:
        a = order * t + np.deg2rad(phase)
        r += amplitude * np.cos(a)
        dr -= order * amplitude * np.sin(a)
    c, s = np.cos(t), np.sin(t)
    axes = np.asarray(spec['axes'])
    p = np.column_stack((r * c, r * s)) * axes
    tangent = np.column_stack((dr * c - r * s, dr * s + r * c)) * axes
    return p, tangent


def reflect(p, tangent, source):
    angle = np.deg2rad(source['angle'])
    d = np.stack((np.cos(angle), np.sin(angle)))
    incident = np.broadcast_to(d, p.shape) if source['kind'] == 'parallel' else unit(p - d * source['radius'])
    n = unit(np.column_stack((-tangent[:, 1], tangent[:, 0])))
    return incident - 2 * np.sum(incident * n, axis=1, keepdims=True) * n


def intersections(p, d, reach):
    """Keep both legs strictly forward and within finite exposure length."""
    u, v = d[:-1], d[1:]
    gap = p[1:] - p[:-1]
    den = cross(u, v)
    mask = np.abs(den) > 1e-11
    a = np.divide(cross(gap, v), den, out=np.full_like(den, np.nan), where=mask)
    b = np.divide(cross(gap, u), den, out=np.full_like(den, np.nan), where=mask)
    limits = np.broadcast_to(reach,(len(p),))
    keep = mask & (a > 0) & (b > 0) & (a <= limits[:-1]) & (b <= limits[1:])
    return np.where(keep[:, None], p[:-1] + a[:, None] * u, np.nan)


def first_hit_distances(origins, directions, vertices, reach):
    """Clip normalized rays to the nearest positive hit on a sampled open mirror.

    Caller includes every launch point as a mirror vertex. Do not join the last
    point to the first: closed mirrors already repeat their endpoint.
    """
    starts = vertices[:-1]
    edge = vertices[1:] - starts
    result = np.full(len(origins),reach,dtype=float)
    eps = 1e-9 * max(1.0, np.max(np.abs(vertices)), reach)
    for a in range(0,len(origins),48):
        rays = directions[a:a+48,None,:]
        gap = starts[None,:,:] - origins[a:a+48,None,:]
        det = cross(rays,edge)
        valid = np.abs(det)>1e-13
        with np.errstate(invalid='ignore',divide='ignore'):
            travel = cross(gap,edge) / det
            fraction = cross(gap,rays) / det
        hits = valid & (travel>eps) & (fraction>=-1e-10) & (fraction<=1+1e-10)
        result[a:a+48] = np.min(np.where(hits,travel,reach),axis=1).clip(max=reach)
    return result

"""Independent piecewise-linear distance and supersampled binary scan conversion."""
import numpy as np
from sampling import grid_axis


def polygons(doc,n=256):
    rings = []
    for commands in doc['contours']:
        p = complex(*commands[0][1:])
        vertices = [p]
        for cmd in commands[1:-1]:
            q = complex(*cmd[-2:])
            if cmd[0]=='Q':
                t = np.arange(1,n+1)/n
                # Bernstein form independent of the power-basis solver.
                vertices.extend((1-t)**2*p+2*t*(1-t)*complex(*cmd[1:3])+t*t*q)
            else:
                vertices.append(q)
            p=q
        if vertices[-1]!=vertices[0]:
            vertices.append(vertices[0])
        rings.append(np.array(vertices))
    return rings


def boundary_probes(rings, pitch):
    """Approximately uniform arc-length sampling, including straight edges."""
    result = []
    for ring in rings:
        starts, ends = ring[:-1], ring[1:]
        lens = abs(ends-starts)
        keep = lens>0
        starts, ends, lens = starts[keep], ends[keep], lens[keep]
        length = np.r_[0.,np.cumsum(lens)]
        positions = np.arange(0.,length[-1],pitch)
        idx = np.searchsorted(length,positions,side='right')-1
        t = (positions-length[idx])/lens[idx]
        result.extend(starts[idx]+(ends[idx]-starts[idx])*t)
        # Include path corners whose distance may exceed the nearby sample.
        directions = (ends-starts)/lens
        corners = abs(directions-np.roll(directions,1))>.05
        result.extend(starts[corners])
    return np.array(result)


def line_arrays(rings):
    starts = np.concatenate([ring[:-1] for ring in rings])
    ends = np.concatenate([ring[1:] for ring in rings])
    keep = starts!=ends
    return starts[keep],ends[keep]


def windings(starts,ends,y,xs):
    keep = (starts.imag>y) != (ends.imag>y)
    s, e = starts[keep], ends[keep]
    xcross = s.real+(y-s.imag)*(e.real-s.real)/(e.imag-s.imag)
    order = np.argsort(xcross)
    prefix = np.r_[0,np.cumsum(np.sign(e.imag-s.imag)[order])]
    return prefix[-1]-prefix[np.searchsorted(xcross[order],xs,'right')]


def polygon_dist(z, starts, ends):
    d = ends-starts
    t = np.clip(((z-starts)*d.conjugate()).real/abs(d)**2,0,1)
    return float(min(abs(starts+t*d-z)))


def ref_coverage(rings,view,rule,size,samples=8):
    starts,ends = line_arrays(rings)
    xs = grid_axis(view,size*samples)
    out = []
    for y in grid_axis(view,size*samples,True):
        w = windings(starts,ends,y,xs)
        out.append((w!=0) if rule=='nonzero' else (w%2!=0))
    return np.array(out).reshape(size,samples,size,samples).mean(axis=(1,3))

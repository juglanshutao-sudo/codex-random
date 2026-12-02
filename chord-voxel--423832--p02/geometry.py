"""Chord traversal and quadrature for nonnegative piecewise-constant densities."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
import math


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, F, Decimal)):
        raise ValueError('coordinates and densities must be finite numbers')
    if isinstance(value, Decimal) and (not value.is_finite() or abs(value.adjusted()) > 1000):
        raise ValueError('decimal magnitude exceeds the supported exponent range')
    return F(value)


def vector(value):
    if not isinstance(value,(list,tuple)) or len(value) != 3:
        raise ValueError('expected a three-coordinate vector')
    return tuple(map(number,value))


class Grid:
    def __init__(self, shape, origin, spacing, density):
        if not isinstance(shape,(list,tuple)) or len(shape) != 3 or any(type(n) is not int or n < 1 for n in shape):
            raise ValueError('shape must contain three positive integers')
        self.shape = tuple(shape)
        self.origin, self.spacing = vector(origin), vector(spacing)
        if min(self.spacing) <= 0:
            raise ValueError('spacing must be positive on each axis')
        if not isinstance(density,(list,tuple)) or len(density) != math.prod(shape):
            raise ValueError('density must be a flat array with nx * ny * nz entries; x varies fastest')
        self.density = tuple(map(number,density))
        if min(self.density) < 0:
            raise ValueError('density must be nonnegative')

    def value(self, cell):
        x,y,z = cell
        nx,ny,_ = self.shape
        return self.density[(z*ny + y)*nx + x]


class Ray:
    def __init__(self, start, end):
        self.start = vector(start)
        self.end = vector(end)
        self.direction = tuple(b-a for a,b in zip(self.start,self.end))

    def length(self, fraction):
        # Scale before conversion: even distant endpoints can clip to a short ray.
        components = (float(delta * fraction) for delta in self.direction)
        length = math.hypot(*components)
        if not math.isfinite(length):
            raise ValueError('result exceeds the finite binary64 output range')
        return length


@dataclass(frozen=True)
class Chord:
    cell: tuple
    start: F
    stop: F


def clipped(grid, ray):
    if not any(ray.direction):
        return None
    entering, leaving = F(0), F(1)
    for p,d,lo,h,n in zip(ray.start,ray.direction,grid.origin,grid.spacing,grid.shape):
        hi = lo + h*n
        if not d:
            if p < lo or p >= hi:
                return None
            continue
        u,v = sorted(((lo-p)/d,(hi-p)/d))
        entering, leaving = max(entering,u), min(leaving,v)
        if entering >= leaving:
            return None
    return entering,leaving


def trace(grid, ray):
    """Visit each positive-length cell once; simultaneous planes advance together."""
    bounds = clipped(grid,ray)
    if bounds is None:
        return []
    t,end = bounds
    cell,steps,events,strides = [],[],[],[]
    for p,d,lo,h in zip(ray.start,ray.direction,grid.origin,grid.spacing):
        at = (p+t*d-lo)/h
        index = math.ceil(at)-1 if d < 0 else math.floor(at)
        step = (d > 0) - (d < 0)
        cell.append(index)
        steps.append(step)
        if d:
            face = lo + (index + (step > 0))*h
            events.append((face-p)/d)
            strides.append(h/abs(d))
        else:
            events.append(None)
            strides.append(None)
    chords = []
    while t < end:
        stop = min(end, *(v for v in events if v is not None))
        chords.append(Chord(tuple(cell),t,stop))
        if stop == end:
            break
        for axis,event in enumerate(events):
            if event == stop:
                cell[axis] += steps[axis]
                events[axis] += strides[axis]
        t = stop
    return chords


def integral(grid, ray, chords):
    weight = sum((c.stop-c.start)*grid.value(c.cell) for c in chords)
    return ray.length(weight)


def midpoint(grid, ray, n):
    if type(n) is not int or n <= 0:
        raise ValueError('sample count must be a positive integer')
    bounds = clipped(grid,ray)
    if bounds is None:
        return 0.0
    a,b = bounds
    dt = (b-a)/n
    density_sum = 0
    for j in range(n):
        t = a + (2*j+1)*dt/2
        cell = tuple((p+t*d-lo)//h for p,d,lo,h in
                     zip(ray.start,ray.direction,grid.origin,grid.spacing))
        density_sum += grid.value(cell)
    return ray.length(density_sum*dt)


def cell_oracle(grid, ray):
    """Compute independent per-cell world-space box intervals, without DDA or clipped()."""
    if ray.start == ray.end:
        return []
    slabs = []
    for axis, n in enumerate(grid.shape):
        hits = []
        for i in range(n):
            low = grid.origin[axis] + i*grid.spacing[axis]
            high = low + grid.spacing[axis]
            start,end = ray.start[axis],ray.end[axis]
            if start == end:
                if low <= start < high:
                    hits.append((i,F(0),F(1)))
            else:
                t1, t2 = sorted(((low-start)/(end-start), (high-start)/(end-start)))
                left,right = max(F(0),t1),min(F(1),t2)
                if left < right:
                    hits.append((i,left,right))
        slabs.append(hits)
    result = []
    for xs,ys,zs in product(*slabs):
        left,right = max(xs[1],ys[1],zs[1]),min(xs[2],ys[2],zs[2])
        if left < right:
            result.append(Chord((xs[0],ys[0],zs[0]),left,right))
    return sorted(result,key=lambda chord:chord.start)

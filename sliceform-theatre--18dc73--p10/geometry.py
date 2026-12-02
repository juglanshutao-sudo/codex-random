"""Millimetre geometry and conservative continuous sweep of cut polygonal plates."""
from dataclasses import dataclass, field
from math import cos, exp, isfinite, pi, sqrt

PRESETS = {
    'pear': (92, 76, 87, 'Orchard bell', '01', '#648e37', '#b9cf69'),
    'fish': (142, 53, 56, 'Reed swimmer', '02', '#166b70', '#69b8b2'),
    'ridge': (144, 80, 65, 'Folded range', '03', '#aa4d32', '#edaa78'),
}
EPS = 1e-6


@dataclass
class Plate:
    id: str
    family: str
    station: float
    extent: float
    slots: list = field(default_factory=list)
    polygon: list = field(default_factory=list)


def vertical(shape, x, y, width, depth, height):
    """One closed vertical interval at each interior point of an elliptical footprint."""
    u, v = 2*x/width, 2*y/depth
    f = sqrt(max(0, 1-u*u-v*v))
    if shape == 'pear':
        return (-.37*height*f, height*f*(.12+.52*exp(-4.7*((u-.08)**2+v*v))))
    if shape == 'fish':
        tail = .90*exp(-((u+.88)/.12)**2)
        waist = .60*exp(-((u+.61)/.16)**2)
        body = .30*exp(-((u-.13)/.45)**2)
        h = height*.49*f*(.76+body+tail-waist)
        spine = height*.043*(1-2*u*u)
        return spine-h, spine+h
    peaks = .13
    for a, b, radius, gain in [(-.51,.04,.48,.68), (.04,-.14,.38,.86), (.50,.08,.42,.72)]:
        peaks += gain*max(0,1-sqrt(((u-a)/radius)**2+((v-b)/(.9*radius))**2))
    return 0, height*f*peaks


def polygon(plate, profile):
    edge = plate.extent
    # Cosine nodes resolve the high-curvature tips near the footprint boundary.
    count = max(100, int(edge*3))
    grid = [-edge*cos(pi*i/count) for i in range(count+1)]
    def trace(upper):
        points, current = [], -edge
        active = plate.slots if upper == (plate.family == 'A') else []
        for left, right, stop in [*active, (edge, edge, None)]:
            for s in [current, *(u for u in grid if current+EPS < u < left-EPS), left]:
                points.append((s, profile(s)[int(upper)]))
            if stop is not None:
                points.extend([(left, stop), (right, stop)])
            current = right
        return points
    return trace(True) + trace(False)[::-1]


def band_range(plate, center, thickness):
    """z envelope of the extruded part inside the other plate's thickness band."""
    lo, hi = center-thickness/2, center+thickness/2
    vertices = plate.polygon
    if hi <= -plate.extent or lo >= plate.extent:
        return None
    heights = []
    for i, (x,z) in enumerate(vertices):
        if lo <= x <= hi:
            heights.append(z)
        x2,z2 = vertices[(i+1)%len(vertices)]
        for wall in (lo,hi):
            if min(x,x2) < wall < max(x,x2):
                heights.append(z+(z2-z)*(wall-x)/(x2-x))
    return (min(heights),max(heights)) if heights else None


def sweep(fixed, moving, thickness):
    collisions = []
    for b in moving:
        for a in fixed:
            ar = band_range(a, b.station, thickness)
            br = band_range(b, a.station, thickness)
            # The moving strip arrives from above. Envelope minimum decreases
            # monotonically, so this test covers every intermediate offset.
            if ar and br and ar[1] > br[0]+EPS:
                collisions.append((a.id, b.id, round(ar[1]-br[0],4)))
    return collisions


def build(shape, width=None, spacing=12, thickness=.38, clearance=.16, relief=.08, aspect=1):
    if shape not in PRESETS:
        raise ValueError('unknown silhouette')
    base, depth, height = PRESETS[shape][:3]
    width = base if width is None else width
    if not all(isfinite(v) for v in (width,spacing,thickness,clearance,relief,aspect)):
        raise ValueError('parameters must be finite')
    if not 45 <= width <= 182 or not .55 <= aspect <= 1.65:
        raise ValueError('width must be 45..182 mm and height factor 0.55..1.65')
    if not .15 <= thickness <= 2 or not .03 <= clearance <= 1 or not 0 <= relief <= .5:
        raise ValueError('card 0.15..2, total clearance 0.03..1, depth relief 0..0.5 mm')
    slot = thickness+clearance
    bridge = max(1.5,3*thickness)
    if not slot+bridge <= spacing <= 40:
        raise ValueError('spacing leaves too little paper between slots or exceeds 40 mm')
    depth *= width/base
    height *= width/base*aspect
    def plates(family, across, along):
        n = int(.82*across/2/spacing)
        if n < 1:
            raise ValueError(f'{family} needs at least 3 stations; decrease spacing or increase width')
        return [Plate(f'{family}{i+n+1:02d}',family,i*spacing,
                      along/2*sqrt(1-(2*i*spacing/across)**2)) for i in range(-n,n+1)]
    aa, bb = plates('A',depth,width), plates('B',width,depth)
    joins = []
    for a in aa:
        for b in bb:
            x,y = b.station,a.station
            if abs(x) >= a.extent or abs(y) >= b.extent:
                continue
            if min(a.extent-abs(x),b.extent-abs(y)) < slot/2+bridge:
                raise ValueError(f'{a.id}/{b.id}: narrow edge bridge; adjust spacing')
            bottom,top = vertical(shape,x,y,width,depth,height)
            mid = (top+bottom)/2
            for plate,s,stop in [(a,x,mid-relief/2),(b,y,mid+relief/2)]:
                for k in [s-slot/2, s, s+slot/2]:
                    xx,yy = (k,y) if plate.family == 'A' else (x,k)
                    lo,hi = vertical(shape,xx,yy,width,depth,height)
                    if min(stop-lo,hi-stop) < bridge:
                        raise ValueError(f'{a.id}/{b.id}: short joint; adjust spacing or height')
                plate.slots.append((s-slot/2,s+slot/2,stop))
            joins.append((a.id,b.id,x,y,bottom,top,mid-relief/2,mid+relief/2,slot))
    for p in aa+bb:
        if len(p.slots)<2:
            raise ValueError(f'{p.id}: fewer than two joints')
        def at(s):
            x,y = (s,p.station) if p.family == 'A' else (p.station,s)
            return vertical(shape,x,y,width,depth,height)
        p.polygon = polygon(p,at)
    hits = sweep(aa,bb,thickness)
    if hits:
        raise ValueError(f'descending path obstructed {hits[0]}; adjust spacing')
    return aa, bb, joins

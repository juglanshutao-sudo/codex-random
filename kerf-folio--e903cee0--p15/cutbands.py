"""Measure clear space between serialized engraving paths and physical cut bands."""
import math
import re
from record import require, q

MOVE = re.compile(r"([ML])([\d.\-]+) ([\d.\-]+)")


def contains(vertices, point):
    """Even-odd crossing for Folio's orthogonal closed outlines."""
    x,y = point
    hits = sum(a[0] > x and (a[1] > y) != (b[1] > y)
               for a,b in zip(vertices, vertices[1:]+vertices[:1]) if a[0]==b[0])
    return hits % 2 == 1


def point_distance(p,a,b):
    dx,dy = b[0]-a[0], b[1]-a[1]
    length2 = dx*dx+dy*dy
    if length2 == 0:
        return math.dist(p,a)
    t = max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length2))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def segment_distance(a,b,c,d):
    # c,d is a horizontal or vertical cut segment.
    axis = 0 if c[0]==d[0] else 1
    other = 1-axis
    delta = b[axis]-a[axis]
    if delta:
        t = (c[axis]-a[axis])/delta
        if 0 <= t <= 1:
            p = a[other]+t*(b[other]-a[other])
            if min(c[other],d[other]) <= p <= max(c[other],d[other]):
                return 0
    return min(point_distance(a,c,d),point_distance(b,c,d),point_distance(c,a,b),point_distance(d,a,b))


def material_clearance(contours, mark, dims, kerf):
    radius = kerf/2
    beam_to_page = min(min(x,y,dims[0]-x,dims[1]-y) for poly in contours for x,y in poly) - radius
    require(beam_to_page > 0, "beam reaches the page edge; start a coupon with the refined kerf")
    nearest = math.inf
    edges = [(a,b) for poly in contours for a,b in zip(poly,poly[1:]+poly[:1])]
    for path in mark:
        prev = None
        for op,x,y in MOVE.findall(path.attrib["d"]):
            pt = (float(x),float(y))
            if op == "M":
                require(any(contains(poly,pt) for poly in contours), "engraving is outside the material")
            else:
                for c,d in edges:
                    # Rectangle separation is a lower bound on finite segment distance.
                    if (max(c[0],d[0])+nearest < min(pt[0],prev[0]) or
                        min(c[0],d[0])-nearest > max(pt[0],prev[0]) or
                        max(c[1],d[1])+nearest < min(pt[1],prev[1]) or
                        min(c[1],d[1])-nearest > max(pt[1],prev[1])):
                        continue
                    nearest = min(nearest, segment_distance(prev,pt,c,d))
            prev=pt
    ink_clearance = nearest - radius - float(mark.get("stroke-width"))/2
    require(ink_clearance > 0, "beam reaches an engraved mark; start a coupon with the refined kerf")
    result = {"beam_to_page_mm":q(beam_to_page), "engraving_clearance_mm":q(ink_clearance)}
    if len(contours)>1:
        separation = min(p[0] for p in contours[1])-max(p[0] for p in contours[0])-kerf
        require(separation>0, "beam paths of separate parts overlap")
        result["between_cut_bands_mm"]=q(separation)
    return result

"""GeographicLib inverse/direct operations and an independent spherical bearing."""
import ctypes as ct
import ctypes.util
import math
from dataclasses import dataclass

WGS_A = 6378137.0
WGS_F = 1 / 298.257223563
SPHERE_R = 6371008.8


@dataclass(frozen=True)
class Path:
    s: float     # shortest distance in metres
    a1: float    # forward azimuth at departure, degrees
    a2: float    # forward azimuth on arrival, degrees
    m: float     # reduced length, metres


def angle(degrees):
    return math.remainder(degrees, 360.0)


def sphere_bearing(start, end):
    """Analytic great-circle initial bearing, None at a coincident/antipodal pair."""
    p, q = map(math.radians, [start[0], end[0]])
    dl = math.radians(angle(end[1] - start[1]))
    east = math.cos(q) * math.sin(dl)
    north = math.cos(p) * math.sin(q) - math.sin(p) * math.cos(q) * math.cos(dl)
    if math.hypot(east, north) < 1e-15:
        return None
    return math.degrees(math.atan2(east, north))


class Geodesic:
    def __init__(self, sphere=False):
        self.sphere = sphere
        a, f = (SPHERE_R, 0.0) if sphere else (WGS_A, WGS_F)
        name = ctypes.util.find_library("proj")
        # This structure layout is verified against PROJ's version-25 shared ABI.
        if name == "libproj.so.25":
            self.library = ct.CDLL(name)
            self.backend = name
            d, p = ct.c_double, ct.POINTER(ct.c_double)
            self.state = (d * (9 + 6 + 15 + 21))()
            self.library.geod_init.argtypes = [p, d, d]
            self.library.geod_init.restype = None
            self.library.geod_geninverse.argtypes = [p] + [d] * 4 + [p] * 7
            self.library.geod_geninverse.restype = d
            self.library.geod_direct.argtypes = [p] + [d] * 4 + [p] * 3
            self.library.geod_direct.restype = None
            self.library.geod_init(self.state, a, f)
        else:
            try:
                import geographiclib
                from geographiclib.geodesic import Geodesic as PythonGeodesic
            except ImportError as exc:
                raise RuntimeError("需要 libproj.so.25 或 python -m pip install geographiclib") from exc
            self.library = None
            self.engine = PythonGeodesic(a, f)
            self.backend = "geographiclib " + geographiclib.__version__

    def inverse(self, p, q):
        if self.library is None:
            r = self.engine.Inverse(*p, *q, self.engine.STANDARD | self.engine.REDUCEDLENGTH)
            return Path(r["s12"], r["azi1"], r["azi2"], r["m12"])
        vals = [ct.c_double() for _ in range(4)]
        self.library.geod_geninverse(self.state, *p, *q, *(ct.byref(v) for v in vals),
                                     None, None, None)
        return Path(*(v.value for v in vals))

    def direct(self, p, direction, distance):
        if self.library is None:
            r = self.engine.Direct(*p, direction, distance)
            return (r["lat2"], r["lon2"]), r["azi2"]
        vals = [ct.c_double() for _ in range(3)]
        self.library.geod_direct(self.state, *p, direction, distance, *(ct.byref(v) for v in vals))
        return (vals[0].value, vals[1].value), vals[2].value

    def multiplicity(self, p, q, route):
        if route.s == 0 or (abs(p[0]) == 90 and p[0] == -q[0]):
            return "continuum"
        if p[0] != -q[0]:
            return "unique"
        if self.sphere:
            return "continuum" if abs(angle(q[1] - p[1])) == 180 else "unique"
        # The swappable endpoint azimuths characterize the oblate cut segment.
        if abs(angle(route.a1 - route.a2)) > 1e-10:
            return "double"
        return "unique"


def bisect(func, lo, hi):
    """Caller brackets a sign change. Bound iteration even at a rounded coordinate."""
    positive = func(lo) > 0
    for _ in range(43):
        mid = (lo + hi) / 2
        val = func(mid)
        if val == 0:
            return mid
        if (val > 0) == positive:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cut_crossings(earth, start, center, end, heading, arrival, radius):
    """Count transverse intersections with the WGS84 double-shortest segment."""
    if earth.sphere or abs(start[0]) == 90:
        return 0
    def coords(m):
        return earth.direct(center, heading, m)
    def side(m):
        return coords(m)[0][0] + start[0]
    bounds = [(0.0, center[0] + start[0]), (radius, end[0] + start[0])]
    # A metric perturbation <= 100 km can have at most one latitude turning point.
    north = lambda az: math.cos(math.radians(az))
    if north(heading) * north(arrival) < -1e-20:
        t = bisect(lambda m: north(coords(m)[1]), 0, radius)
        bounds.insert(1, (t, side(t)))
    count = 0
    for (lo, v0), (hi, v1) in zip(bounds, bounds[1:]):
        if v0 * v1 >= 0:
            continue
        q = (-start[0], coords(bisect(side, lo, hi))[0][1])
        if earth.multiplicity(start, q, earth.inverse(start, q)) == "double":
            count += 1
    return count

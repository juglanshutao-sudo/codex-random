"""Minimum-curvature geometry in north, east, down coordinates."""
from bisect import bisect_left
from dataclasses import dataclass
from math import atan2, cos, degrees, dist, hypot, isfinite, pi, radians, sin

ANTI_MARGIN = 1e-8


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def direction(inc, azi):
    if inc == 0:
        return (0.0, 0.0, 1.0)
    if inc == 180:
        return (0.0, 0.0, -1.0)
    i, a = radians(inc), radians(azi)
    return (sin(i)*cos(a), sin(i)*sin(a), cos(i))


def sinc(x):
    return sin(x)/x if x else 1.0


@dataclass
class Arc:
    u: tuple
    side: tuple
    beta: float
    length: float

    @classmethod
    def between(cls, u, v, length, index):
        # Half-angle form resolves small doglegs even when the dot rounds to 1.
        beta = 2*atan2(dist(u, v), hypot(*(a+b for a, b in zip(u, v))))
        if pi-beta <= ANTI_MARGIN:
            raise ValueError(f"测站 {index}→{index+1} 的方向近反平行，弧平面不确定")
        normal = cross(u, v)
        magnitude = hypot(*normal)
        side = cross(tuple(x/magnitude for x in normal), u) if magnitude else (0., 0., 0.)
        return cls(u, side, beta, length)

    def at(self, distance, origin):
        angle = self.beta * (distance/self.length)
        # The midpoint tangent times sinc(half-angle) is the mean tangent.
        h = angle/2
        scale = distance * sinc(h)
        point = tuple(o + scale*(cos(h)*u + sin(h)*v)
                      for o, u, v in zip(origin, self.u, self.side))
        tangent = tuple(cos(angle)*u + sin(angle)*v for u, v in zip(self.u, self.side))
        if not all(map(isfinite, point)):
            raise ValueError("累计坐标超过数值范围")
        return point, tangent


class Survey:
    def __init__(self, stations, frame):
        if len(stations) < 2:
            raise ValueError("至少需要两个测站")
        self.stations = stations
        self.depths = [row[0] for row in stations]
        self.frame = frame
        self.span = 30 if frame["length_unit"] == "m" else 100
        self.arcs = []
        self.points = [tuple(frame[k] for k in ("tie_north", "tie_east", "tie_tvd"))]
        tangents = []
        for index, (md, inc, azi) in enumerate(stations, 1):
            if md < 0 or not 0 <= inc <= 180 or not 0 <= azi < 360:
                raise ValueError(f"测站 {index} 需要 MD≥0、井斜 0–180°、方位 0≤A<360°")
            tangents.append(direction(inc, azi))
            if index == 1:
                continue
            length = md-self.depths[index-2]
            if length <= 0:
                raise ValueError(f"测站 {index} 的 MD 必须严格递增")
            arc = Arc.between(tangents[-2], tangents[-1], length, index-1)
            if not isfinite(degrees(arc.beta)*self.span/length):
                raise ValueError(f"测站 {index-1}→{index} 的 DLS 超过数值范围")
            self.arcs.append(arc)
            self.points.append(arc.at(length, self.points[-1])[0])

    def at(self, md):
        if not isfinite(md) or not self.depths[0] <= md <= self.depths[-1]:
            raise ValueError(f"MD {md} 超出可查询范围 [{self.depths[0]}, {self.depths[-1]}]")
        right = bisect_left(self.depths, md)
        left = max(0, right-1)
        beta, dls, fraction = None, None, 0.0
        if right:
            arc = self.arcs[left]
            offset = md-self.depths[left]
            fraction = offset/arc.length
            beta = degrees(arc.beta)
            dls = beta*self.span/arc.length
        if md == self.depths[right]:
            point = self.points[right]
            _, inc, azi = self.stations[right]
            if inc in (0,180):
                azi = None
            kind = "station"
        else:
            point, tangent = arc.at(offset, self.points[left])
            n, e, down = tangent
            horizontal = hypot(n, e)
            inc = degrees(atan2(horizontal, down))
            azi = degrees(atan2(e, n)) % 360.0 if horizontal > 1e-15 else None
            if azi == 360.0:
                azi = 0.0
            kind = "interpolated"
        return dict(kind=kind, md=md, inc_deg=inc, azi_deg=azi,
                    north=point[0], east=point[1], tvd=point[2],
                    dogleg_deg=beta, dls_deg=dls, dls_span=self.span,
                    from_station=left+1, to_station=right+1,
                    from_md=self.depths[left], to_md=self.depths[right], fraction=fraction,
                    **{k:self.frame[k] for k in ("name","length_unit","north_reference","md_datum","vertical_datum")})

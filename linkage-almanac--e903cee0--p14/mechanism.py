"""Position kinematics for an ideal planar four-revolute linkage."""
from dataclasses import dataclass
import math


def numeric(value, label):
    if type(value) not in (float, int):
        raise ValueError(f"{label} requires a finite number")
    try:
        result = float(value)
    except OverflowError:
        raise ValueError(f"{label} exceeds floating-point range") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} requires a finite number")
    return result


def half_angle(angle):
    """Signed half-angle terms, exact for multiples of 180 degrees."""
    principal = math.remainder(angle, 360)
    if principal == 0:
        return 0., 1.
    if abs(principal) == 180:
        return math.copysign(1., principal), 0.
    half = math.radians(principal / 2)
    return math.sin(half), math.cos(half)


def close_length(a, b):
    return abs(a - b) <= 8 * math.ulp(max(a, b))


@dataclass
class Model:
    name: str
    unit: str
    ground: float
    crank: float
    coupler: float
    rocker: float
    point: tuple
    branch: str

    def __post_init__(self):
        ls = self.ground, self.crank, self.coupler, self.rocker
        self.scale = max(ls)
        self.g, self.a, self.b, self.c = [x / self.scale for x in ls]
        if min(self.g, self.a, self.b, self.c) < 64 * math.ulp(1.0):
            raise ValueError("link length ratio is below coordinate resolution")
        self.minimum = abs(self.g - self.a)
        self.maximum = self.g + self.a
        self.inner = abs(self.b - self.c)
        self.outer = self.b + self.c
        self.events = []
        for distance, kind in [(self.inner, "internal"), (self.outer, "external")]:
            if close_length(distance, self.minimum):
                angle = 0.
            elif close_length(distance, self.maximum):
                angle = 180.
            elif not self.minimum < distance < self.maximum:
                continue
            else:
                left = (distance - self.minimum) * (distance + self.minimum)
                right = (self.maximum - distance) * (self.maximum + distance)
                angle = math.degrees(2 * math.atan2(math.sqrt(left), math.sqrt(right)))
            self.events.append((angle, "coincident" if distance == self.minimum == 0 else kind))
        # Such a tangency has two feasible sides. A smooth continuation swaps
        # the signed triangle root when the input goes through this angle.
        self.change_points = [alpha for alpha, kind in self.events
                              if (alpha, kind) in [(0., "internal"), (180., "external")]]

    def operating_windows(self, floor):
        """Intervals of unique reachable poses meeting an acute angle floor."""
        if not math.isfinite(floor) or not 0 <= floor <= 90:
            raise ValueError("minimum transmission angle must be between 0 and 90 degrees")
        # The angle at B may be acute or obtuse. Restrict both sides of 90°.
        # d² = (b-c)² + 4bc sin²(gamma/2) bounds the required pin separation.
        if floor == 0:
            low, high = self.inner, self.outer
        elif floor == 90:
            low = high = math.hypot(self.b, self.c)
        else:
            half = math.radians(floor / 2)
            scale = 2 * math.sqrt(self.b * self.c)
            low = math.hypot(self.inner, scale*math.sin(half))
            high = math.hypot(self.inner, scale*math.cos(half))
        if (low > self.maximum and not close_length(low, self.maximum) or
                high < self.minimum and not close_length(high, self.minimum)):
            return []

        def crank_angle(distance):
            if distance <= self.minimum or close_length(distance, self.minimum):
                return 0.
            if distance >= self.maximum or close_length(distance, self.maximum):
                return 180.
            left = (distance-self.minimum)*(distance+self.minimum)
            right = (self.maximum-distance)*(self.maximum+distance)
            return math.degrees(2*math.atan2(math.sqrt(left),math.sqrt(right)))

        lo, hi = crank_angle(low), crank_angle(high)
        arcs = [(lo, 360-lo)] if hi == 180 else [(lo,hi),(360-hi,360-lo)]
        windows = []
        for start, end in arcs:
            # Concentric equal circles give no unique assembly at this input.
            closed_start = not (self.minimum == 0 and start in (0,360))
            closed_end = not (self.minimum == 0 and end in (0,360))
            if start != end or (closed_start and closed_end):
                windows.append(dict(from_deg=start,to_deg=end,
                                    include_from=closed_start,include_to=closed_end))
        return windows

    def sign(self, angle):
        switches = sum(math.floor((angle - alpha) / 360) - math.floor((90 - alpha) / 360)
                       for alpha in self.change_points)
        return (1 if self.branch == "open" else -1) * (-1 if switches % 2 else 1)

    def frame(self, angle):
        s, k = half_angle(angle)
        ay = 2 * self.a * s * k
        ax = self.a * (1 - 2 * s*s)
        dx = self.g - self.a + 2 * self.a * s*s
        dy = -ay
        d = math.hypot(dx, dy)
        frame = dict(angle_deg=angle, status=None, diagnosis=None,
                     ax=ax*self.scale, ay=ay*self.scale, bx=None, by=None,
                     px=None, py=None, transmission_deg=None, closure_error=None)
        if d == 0:
            same = self.coupler == self.rocker
            frame.update(status="indeterminate" if same else "impossible",
                         diagnosis="coincident equal circles" if same else "concentric unequal circles")
            return frame
        folded = abs(math.remainder(angle, 360))
        event = next((kind for alpha, kind in self.events if
                      abs(alpha-folded) <= 8*math.ulp(max(alpha,folded))), None)
        # Squared triangle margins, measured from the nearest extremal
        # cancellation for a change point, then used in Heron's altitude.
        outer_margin = math.fsum((self.b, self.c, -d)) * (self.outer + d)
        inner_margin = math.fsum((d, -max(self.b, self.c), min(self.b, self.c))) * (d + self.inner)
        if (180., "external") in self.events:
            outer_margin = 4*self.g*self.a*k*k
        elif (0., "external") in self.events:
            outer_margin = -4*self.g*self.a*s*s
        if (0., "internal") in self.events:
            inner_margin = 4*self.g*self.a*s*s
        elif (180., "internal") in self.events:
            inner_margin = -4*self.g*self.a*k*k
        if event:
            height = 0.
        elif outer_margin < 0 or inner_margin < 0:
            frame.update(status="impossible", diagnosis="separated circles" if outer_margin < 0
                         else "one circle inside the other")
            return frame
        else:
            height = math.sqrt(outer_margin)*math.sqrt(inner_margin)/(2*d)
        # Project the shorter link first. At comparable center distance and
        # large radius, (d-R)(d+R) retains the small difference. When the
        # centers nearly coincide, factor the difference between radii instead.
        short, long = sorted((self.b, self.c))
        if d < long / 2:
            along = .5 * (d + (short-long)*(short+long)/d)
        else:
            along = ((d-long)*(d+long) + short*short)/(2*d)
        u, v = dx/d, dy/d
        h = self.sign(angle)*height
        if self.b <= self.c:
            cx, cy = along*u - h*v, along*v + h*u
            rx, ry = cx-dx, cy-dy
            bx, by = ax+cx, ay+cy
        else:
            rx, ry = -along*u - h*v, -along*v + h*u
            cx, cy = rx+dx, ry+dy
            bx, by = self.g+rx, ry
        # Unit coupler direction and its left normal define the tracer frame.
        ux, uy = cx/self.b, cy/self.b
        p, q = self.point
        mu = math.degrees(math.atan2(abs(cx*ry - cy*rx), abs(cx*rx + cy*ry)))
        frame.update(status="toggle" if event else "regular",
                     diagnosis=f"{event} tangency" if event else "two assembly roots",
                     bx=bx*self.scale, by=by*self.scale,
                     px=ax*self.scale+p*ux-q*uy, py=ay*self.scale+p*uy+q*ux,
                     transmission_deg=0. if event else mu,
                     closure_error=max(abs(math.hypot(bx*self.scale-frame["ax"],
                                                      by*self.scale-frame["ay"])-self.coupler),
                                       abs(math.hypot(bx*self.scale-self.ground,
                                                      by*self.scale)-self.rocker)))
        return frame

    def interrupted(self, start, end):
        """An unsampled invalid sector contains a center-distance extremum."""
        lower, upper = sorted((start,end))
        for critical in (0, 180):
            first = critical + 360 * (math.floor((lower-critical)/360) + 1)
            if first < upper and self.frame(critical)["px"] is None:
                return True
        return False


def read_job(config, branch=None):
    if not isinstance(config, dict):
        raise ValueError("job must be a JSON object")
    required = {"name","unit","ground","crank","coupler","rocker","point","branch"}
    if set(config) not in (required | {"angles"}, required | {"sweep"}):
        raise ValueError("provide name, unit, four lengths, point, branch and exactly one of angles or sweep")
    for label in ("name","unit"):
        value = config[label]
        if not isinstance(value,str) or not value.strip() or len(value) > 80 or not value.isprintable():
            raise ValueError(f"{label} must be 1–80 printable characters")
    ls = [numeric(config[key], key) for key in ("ground","crank","coupler","rocker")]
    if min(ls) <= 0:
        raise ValueError("link lengths must be positive")
    if not isinstance(config["point"], list) or len(config["point"]) != 2:
        raise ValueError("point must contain two local coordinates")
    point = tuple(numeric(x,"point") for x in config["point"])
    if max(*ls,*map(abs,point)) > 1e300:
        raise ValueError("coordinates exceed supported drawing range; use larger units")
    if config["branch"] not in ("open","crossed"):
        raise ValueError("branch must be open or crossed")
    if "angles" in config:
        values = config["angles"]
        if not isinstance(values,list) or not 1 <= len(values) <= 100001:
            raise ValueError("angles must contain 1–100001 input angles")
        angles = [numeric(v,"angle") for v in values]
    else:
        sweep = config["sweep"]
        if not isinstance(sweep,dict) or set(sweep) != {"start","stop","intervals"}:
            raise ValueError("sweep requires start, stop and intervals")
        n = sweep["intervals"]
        if type(n) is not int or not 1 <= n <= 100000:
            raise ValueError("intervals must be an integer in 1–100000")
        start, stop = (numeric(sweep[key],key) for key in ("start","stop"))
        angles = [start+(stop-start)*(i/n) for i in range(n)] + [stop]
    if any(abs(x)>1e12 for x in angles):
        raise ValueError("angle exceeds 1e12 degrees; reduce the turn count")
    return Model(config["name"],config["unit"],*ls,point,branch or config["branch"]), angles


def solve(model, angles):
    rows = []
    segment = 0
    for angle in angles:
        row = model.frame(angle)
        if row["px"] is None:
            row["segment"] = None
        else:
            if not rows or rows[-1]["px"] is None or model.interrupted(rows[-1]["angle_deg"],angle):
                segment += 1
            row["segment"] = segment
        rows.append(row)
    return rows

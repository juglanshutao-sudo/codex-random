"""Validation and geometry for a bounded Type 1 alignment chart (millimetres)."""
from dataclasses import dataclass
import math


class SpecError(ValueError):
    pass


def obj(value, keys, where):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise SpecError(f"{where}: expected fields {keys}")
    return value


def number(value, where, lower=-1e7, upper=1e7):
    if type(value) not in (float, int) or not lower <= value <= upper:
        raise SpecError(f"{where}: expected finite number in [{lower:g}, {upper:g}]")
    return float(value)


def pair(value, where):
    if not isinstance(value, list) or len(value) != 2:
        raise SpecError(f"{where}: expected two numbers")
    return value


def words(value, where, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise SpecError(f"{where}: expected 1..{limit} printable characters")
    return value.strip()


@dataclass(frozen=True)
class Axis:
    name: str
    unit: str
    kind: str
    gain: float
    offset: float
    low: float
    high: float

    def term(self, v):
        if self.kind == "log":
            v = math.log(v)
        elif self.kind == "reciprocal":
            v = 1/v
        return self.gain * v + self.offset

    @classmethod
    def load(cls, data, role):
        obj(data, "name unit kind gain offset domain", role)
        lo, hi = (number(v, role) for v in pair(data["domain"], role))
        kind = data["kind"]
        if kind not in ("identity", "affine", "log", "reciprocal"):
            raise SpecError(f"{role}: unknown transform")
        gain, off = number(data["gain"], role), number(data["offset"], role)
        if hi-lo < 1e-8 * max(1, abs(lo), abs(hi)) or abs(gain) < 1e-8:
            raise SpecError(f"{role}: range or gain too small")
        if kind == "identity" and (gain != 1 or off != 0):
            raise SpecError(f"{role}: identity requires gain 1 and offset 0")
        if kind == "log" and lo <= 0 or kind == "reciprocal" and lo <= 0 <= hi:
            raise SpecError(f"{role}: domain crosses singularity")
        if kind != "affine" and kind != "identity" and min(abs(lo), abs(hi)) < 1e-8:
            raise SpecError(f"{role}: endpoint too near singularity")
        result = cls(words(data["name"], role, 18), words(data["unit"], role, 12),
                     kind, gain, off, lo, hi)
        a, b = result.term(lo), result.term(hi)
        if abs(a-b) < 1e-10 * max(1, abs(a), abs(b)):
            raise SpecError(f"{role}: transformed scale lacks numeric resolution")
        return result


@dataclass
class Edition:
    title: str
    note: str
    formula: str
    axes: dict
    width: float
    height: float
    gap: float
    errors: list
    target: float
    checks: list

    @classmethod
    def load(cls, d):
        obj(d, "title note formula axes paper_mm min_tick_mm contact_mm target_abs checks", "spec")
        axes = {role: Axis.load(item, role) for role, item in obj(d["axes"], "A B C", "axes").items()}
        w, h = pair(d["paper_mm"], "paper")
        checks = d["checks"]
        if not isinstance(checks, list) or not 1 <= len(checks) <= 8:
            raise SpecError("checks: require 1..8 pairs")
        checks = [[number(v, "check") for v in pair(c, "check")] for c in checks]
        for a, b in checks:
            if not (axes["A"].low <= a <= axes["A"].high and axes["B"].low <= b <= axes["B"].high):
                raise SpecError("check outside input axis")
        return cls(words(d["title"], "title", 40), words(d["note"], "note", 100),
                   words(d["formula"], "formula", 65), axes,
                   number(w, "width", 170, 420), number(h, "height", 235, 500),
                   number(d["min_tick_mm"], "min_tick_mm", 0.7, 6),
                   [number(e, "contact_mm", 0, 3) for e in pair(d["contact_mm"], "contact_mm")],
                   number(d["target_abs"], "target_abs", 1e-8), checks)


class Layout:
    def __init__(self, edition):
        self.e = e = edition
        self.top, self.bottom = 79, e.height-64
        length = self.bottom-self.top
        left, right, middle = (e.axes[k] for k in "ABC")
        self.f = f = sorted(left.term(v) for v in (left.low, left.high))
        self.g = g = sorted(right.term(v) for v in (right.low, right.high))
        z = sorted(-middle.term(v) - (f[0]+g[0]) for v in (middle.low, middle.high))
        df, dg = f[1]-f[0], g[1]-g[0]
        span = max(df+dg, z[1])-min(0, z[0])
        self.candidates = []
        for i in range(25, 76):
            t = i/100
            if min(t, 1-t) * (e.width-56) < 33:
                continue
            k = min(length*(1-t)/df, length*t/dg, length/span)
            error = ((1-t)*e.errors[0]+t*e.errors[1])/k
            self.candidates.append((t, k, error))
        self.t, self.k, _ = min(self.candidates, key=lambda p: (p[2], -p[1], abs(p[0]-.5)))
        t, k = self.t, self.k
        room_a, room_b = max(0, length-k*df/(1-t)), max(0, length-k*dg/t)
        room = (1-t)*room_a + t*room_b
        wlo, whi = max(0, -k*z[0]), min(room, length-k*z[1])
        fraction = min(1, max(0, (wlo+whi)/(2*room))) if room > 1e-10 else 0
        self.ua, self.ub = fraction*room_a, fraction*room_b
        self.x = {"A":28, "B":e.width-28, "C":28+t*(e.width-56)}
        # Reserve finite printed resolution for every axis, including disjoint ranges.
        for role, axis in e.axes.items():
            if abs(self.y(role, axis.high)-self.y(role, axis.low)) < max(6, e.gap):
                raise SpecError(f"{role}: printed span below 6 mm; narrow ranges or change paper")

    def y(self, role, v):
        q = self.e.axes[role].term(v)
        if role == "A":
            y = self.k*(q-self.f[0])/(1-self.t)+self.ua
        elif role == "B":
            y = self.k*(q-self.g[0])/self.t+self.ub
        else:
            y = self.k*(-q-(self.f[0]+self.g[0]))+(1-self.t)*self.ua+self.t*self.ub
        return self.bottom-y


def ticks(layout, role):
    """Rank round decimals at every useful decade, then pack by physical clearance."""
    a = layout.e.axes[role]
    points = {a.low: 9, a.high: 9}
    small = min(abs(v) for v in (a.low, a.high) if v != 0)
    span = a.high-a.low
    for power in range(math.floor(math.log10(min(small, span)))-2,
                       math.ceil(math.log10(max(abs(a.low), abs(a.high), span)))+1):
        step = 10.0**power
        # Add near-zero decade windows separately, even for a 10^8:1 range.
        for start, end in ((max(a.low,-10*step), min(a.high,10*step)), (a.low, a.high)):
            first, last = math.ceil(start/step), math.floor(end/step)
            if last-first > 450:
                continue
            for i in range(first,last+1):
                val = float(f"{i*step:.14g}")
                if a.low < val < a.high:
                    priority = power + (0.6 if i%5 == 0 else 0.3 if i%2 == 0 else 0)
                    points[val] = max(points.get(val, -100), priority)
    labels = []
    for v, priority in sorted(points.items(), key=lambda p:(-p[1], p[0])):
        y = layout.y(role,v)
        if all(abs(y-q) >= max(5.2, layout.e.gap)-1e-8 for _,q in labels):
            labels.append((v,y))
    labels.sort()
    for v,y in labels:
        yield v,y,True
    # Every interval has equal *numeric* subdivisions. Its two printed end
    # labels and the count of short marks suffice to recover every mark.
    for (a,p),(b,q) in zip(labels,labels[1:]):
        for n in (10,5,4,2):
            vals = [a+(b-a)*i/n for i in range(1,n)]
            coords = [p]+[layout.y(role,v) for v in vals]+[q]
            if min(abs(u-v) for u,v in zip(coords,coords[1:])) >= layout.e.gap:
                for value,y in zip(vals,coords[1:-1]):
                    yield value,y,False
                break

"""Ideal two-dimensional catenary with known endpoints and material length."""
from dataclasses import dataclass
import math

from mpmath import mp

# Private context keeps this library independent of the caller's global mpmath settings.
M = mp.clone()
M.dps = 70


@dataclass(frozen=True)
class Span:
    x_left_m: object
    y_left_m: object
    x_right_m: object
    y_right_m: object
    length_m: object
    weight_N_per_m: object


@dataclass(frozen=True)
class Mark:
    s_m: float
    x_m: float
    y_m: float
    tension_N: float
    tangent_x_N: float
    tangent_y_N: float


def number(value):
    if isinstance(value, bool):
        raise ValueError("请输入有限数值")
    try:
        value = M.mpf(str(value))
        if not M.isfinite(value) or not math.isfinite(float(value)):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError("请输入可表示的有限数值") from None
    return value


def output(value):
    result = float(value)
    if not math.isfinite(result) or (result == 0 and value != 0):
        raise ValueError("结果超出双精度导出范围。请核对坐标、线重和长度单位")
    return result


@dataclass(frozen=True)
class Curve:
    x_left: object
    y_left: object
    width: object
    rise: object
    length: object
    weight: object
    chord: object
    p: object
    q: object
    a: object

    @property
    def vertex_x(self):
        return self.x_left - self.a * (self.q - self.p)

    def at_parameter(self, u):
        u0 = self.q - self.p
        dx = self.a * (u - u0)
        dy = 2 * self.a * M.sinh((u-u0)/2) * M.sinh((u+u0)/2)
        return dx, dy

    def mark(self, distance):
        u0 = self.q - self.p
        if distance == 0:
            u = u0
        elif distance == self.length:
            u = self.q + self.p
        else:
            u = M.asinh(M.sinh(u0) + distance/self.a)
        dx, dy = self.at_parameter(u)
        horizontal = self.weight * self.a
        return Mark(*(output(z) for z in
                      (distance, self.x_left + dx, self.y_left + dy,
                       horizontal*M.cosh(u), horizontal, horizontal*M.sinh(u))))

    def marks(self, segments):
        if type(segments) is not int or not 1 <= segments <= 10000:
            raise ValueError("segments 应为 1 至 10000 的整数")
        for i in range(segments + 1):
            yield self.mark(self.length * i / segments if i != segments else self.length)

    def supports(self):
        rows = []
        for name, sign, distance in [('left', -1, 0), ('right', 1, self.length)]:
            m = self.mark(distance)
            rows.append(dict(support=name, x_m=m.x_m, y_m=m.y_m,
                             rx_N=sign*m.tangent_x_N, ry_N=sign*m.tangent_y_N,
                             tension_N=m.tension_N))
        return rows

    def lowest(self):
        u0, u1 = self.q - self.p, self.q + self.p
        if u0 >= 0:
            return 'left', output(self.x_left), output(self.y_left)
        if u1 <= 0:
            return 'right', output(self.x_left+self.width), output(self.y_left+self.rise)
        dx, dy = self.at_parameter(0)
        return 'interior', output(self.x_left+dx), output(self.y_left+dy)

    def max_sag(self):
        # Chord-to-cable gap has its maximum where the two slopes are equal.
        dx, dy = self.at_parameter(M.asinh(self.rise/self.width))
        return output(self.x_left+dx), output(dx*self.rise/self.width-dy)


def solve(span):
    xl, yl, xr, yr, length, weight = map(number, vars(span).values())
    width, rise = xr-xl, yr-yl
    if width <= 0:
        raise ValueError("右端 x 必须大于左端 x。竖直跨无此悬链线图形解")
    if weight <= 0 or length <= 0:
        raise ValueError("线重与链长必须大于零")
    chord = M.hypot(width, rise)
    slack = length - chord
    if slack < 0:
        raise ValueError("链长小于端点直线距离")
    if slack <= chord*M.mpf('1e-50'):
        raise ValueError("链长等于弦长或余长低于计算分辨率，无法给出有限张力")
    reduced = M.sqrt((length-abs(rise))*(length+abs(rise)))
    # Rationalization retains small excesses when the cable is nearly taut.
    excess = slack*(length+chord)/(width*(reduced+width))
    lo, hi = M.zero, M.one
    while M.sinh(hi)/hi - 1 < excess:
        hi *= 2
    for _ in range(180):
        mid = (lo+hi)/2
        if M.sinh(mid)/mid - 1 < excess:
            lo = mid
        else:
            hi = mid
    p = (lo+hi)/2
    return Curve(xl, yl, width, rise, length, weight, chord,
                 p, M.asinh(rise/reduced), width/(2*p))

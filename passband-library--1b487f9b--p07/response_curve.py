"""Piecewise linear relative-response curves with exact decimal geometry."""
from bisect import bisect_right
import csv
from fractions import Fraction


class ResponseCurve:
    mass_key = 'response_mass'

    def __init__(self, name, knots):
        self.name = name
        self.x = [x for x, _ in knots]
        self.y = [y for _, y in knots]
        if len(knots) < 2 or any(x <= 0 for x in self.x):
            raise ValueError(f'{name} 需要至少两个正波长')
        if any(a >= b for a, b in zip(self.x, self.x[1:])):
            raise ValueError(f'{name} 的响应波长必须严格递增')
        if any(y < 0 for y in self.y):
            raise ValueError(f'{name} 的响应不得为负')
        self.areas = [Fraction(0)]
        self.support = []
        for (a, ya), (b, yb) in zip(knots, knots[1:]):
            self.areas.append(self.areas[-1] + (b - a) * (ya + yb) / 2)
            if ya or yb:
                if self.support and a == self.support[-1][1]:
                    self.support[-1] = (self.support[-1][0], b)
                else:
                    self.support.append((a, b))
        if not self.areas[-1]:
            raise ValueError(f'{name} 的响应面积为零')
        self.support_length = sum(b - a for a, b in self.support)

    def primitive(self, point):
        if point <= self.x[0]:
            return 0
        if point >= self.x[-1]:
            return self.areas[-1]
        i = bisect_right(self.x, point) - 1
        dx = point - self.x[i]
        slope = (self.y[i + 1] - self.y[i]) / (self.x[i + 1] - self.x[i])
        return self.areas[i] + dx * (self.y[i] + slope * dx / 2)

    def mass(self, a, b):
        return float((self.primitive(b) - self.primitive(a)) / self.areas[-1])

    def describe(self):
        return {'support_nm': [[float(a), float(b)] for a, b in self.support],
                'knot_count': len(self.x), 'response_area_nm': float(self.areas[-1])}


def read_curves(path, unit_factor):
    groups = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        columns = ['name', 'wavelength', 'response', 'unit']
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(columns):
            raise ValueError('曲线表须有 name,wavelength,response,unit 四列')
        for i, row in enumerate(reader, 2):
            if None in row or any(not row[k] or not row[k].strip() for k in columns):
                raise ValueError(f'响应表第 {i} 行有空值或多余列')
            wavelength = Fraction(row['wavelength']) * unit_factor(row['unit'])
            amplitude = Fraction(row['response'])
            groups.setdefault(row['name'].strip(), []).append((wavelength, amplitude))
    if not groups:
        raise ValueError('曲线表为空')
    return [ResponseCurve(name, knots) for name, knots in groups.items()]

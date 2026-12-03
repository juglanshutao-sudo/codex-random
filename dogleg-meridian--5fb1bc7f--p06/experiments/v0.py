"""Independent midpoint quadrature on slerp; run from the project directory."""
import csv
import math
from pathlib import Path


def tangent(inc, azi):
    inc, azi = map(math.radians, (inc, azi))
    return (math.sin(inc) * math.cos(azi), math.sin(inc) * math.sin(azi), math.cos(inc))


def trace(name, start):
    with Path("examples", name + ".csv").open() as f:
        rows = [tuple(map(float, r)) for r in list(csv.reader(f))[1:]]
    n = 2048
    point = list(start)
    result = []
    for (ma, ia, aa), (mb, ib, ab) in zip(rows, rows[1:]):
        a, b = tangent(ia, aa), tangent(ib, ab)
        beta = 2 * math.atan2(math.dist(a, b), math.hypot(*(x+y for x,y in zip(a,b))))
        for j in range(n):
            t = (j + 0.5) / n
            w = (1-t, t) if beta == 0 else (
                math.sin((1-t)*beta) / math.sin(beta), math.sin(t*beta) / math.sin(beta))
            for k in range(3):
                point[k] += (mb-ma)/n * (w[0]*a[k]+w[1]*b[k])
        dls = math.degrees(beta) * (30 if name == "volve-f1" else 100) / (mb-ma)
        print(f"{name} MD {mb:g} NE/TVD {tuple(round(v,8) for v in point)} DLS {dls:.8f}")
        result.append((*point, dls))
    return result


if __name__ == "__main__":
    tutorial = trace("tutorial", [0, 0, 0])[-1]
    assert all(abs(a-b) < 0.005 for a,b in zip(tutorial, (27.22, 19.45, 94.01)))
    actual = trace("volve-f1", [0, 0, 3061.134053])
    for row, tvd, dls in zip(actual, (3099.027254,3136.382977,3173.568060,3184.498981),
                             (.053921,.150103,.134568,0)):
        assert abs(row[2] - tvd) < 1e-5 and abs(row[3] - dls) < 1e-6
    print("PASS: published tutorial and four real-field intervals")

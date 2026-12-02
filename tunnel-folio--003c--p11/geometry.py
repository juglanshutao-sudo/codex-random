"""Physical geometry in mm. Panel origin is its upper left when seen from the front."""
from math import hypot, sqrt


def rail_layout(gaps, flare, fin):
    """A doubled, glued fin is coplanar with each card. Connecting V's bow outward."""
    offset = 0.0
    fins, webs, folds = [], [], []
    for i in range(len(gaps) + 1):
        fins.append((offset, offset + 2 * fin))
        if i:
            folds.append((offset, "root"))
        folds.append((offset + fin, "pinch"))
        offset += 2 * fin
        if i < len(gaps):
            folds.append((offset, "root"))
            facet = hypot(gaps[i] / 2, flare)
            webs.append((offset, offset + facet * 2))
            folds.append((offset + facet, "elbow"))
            offset += 2 * facet
    return fins, webs, folds, offset


def project(point, z, eye, distance):
    k = distance / (distance + z)
    return tuple(e + (p-e) * k for p, e in zip(point, eye))


if __name__ == "__main__":
    gaps = [12, 15, 17]
    fins, webs, folds, length = rail_layout(gaps, 6, 5)
    recovered = [2 * sqrt(((b-a)/2)**2 - 6**2) for a, b in webs]
    assert all(abs(a-b) < 1e-8 for a, b in zip(gaps, recovered))
    assert len(fins) == 4 and len(folds) == 13
    assert project((30, 0), 50, (0, 0), 100) == (20, 0)
    print(f"4 stations, 13 scores, flat length {length:.3f} mm")
    print("Recovered open gaps:", [round(g, 6) for g in recovered])
    print("Projected 30 mm lateral offset at z=50 mm onto 20 mm at z=0 mm.")

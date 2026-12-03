"""Find and independently measure lattice designs compatible with partial observations."""
import argparse
from fractions import Fraction
import json

from census import measure


def rectangle(x, y, w, h):
    return [[x,y], [x+w,y], [x+w,y+h], [x,y+h]]


def designs(side):
    for w in range(1, side + 1):
        for h in range(1, side + 1):
            outer = rectangle(0, 0, w, h)
            area, edge = w*h, 2*(w+h)
            inner = (w-1)*(h-1)
            yield "rectangle", (area, edge, inner), [outer]
            for u in range(1, w):
                for v in range(1, h):
                    ring = [[0,0],[w,0],[w,h-v],[w-u,h-v],[w-u,h],[0,h]]
                    yield "corner cut", (area-u*v, edge, inner-u*v), [ring]
            for u in range(1, w-1):
                for v in range(1, h-1):
                    yield "frame", (area-u*v, edge+2*(u+v), inner-(u+1)*(v+1)), [
                        outer, rectangle(1,1,u,v)]
            if w >= 5 and h >= 3:
                yield "two apertures", (area-2, edge+8, inner-8), [
                    outer, rectangle(1,1,1,1), rectangle(3,1,1,1)]


def lookup(side, area=None, boundary=None, interior=None):
    observed = (area, boundary, interior)
    if not 1 <= side <= 24 or all(x is None for x in observed):
        raise ValueError("choose side 1..24 and supply at least one observation")
    if ((area is not None and area <= 0) or (boundary is not None and boundary < 3)
            or (interior is not None and interior < 0)):
        raise ValueError("invalid sign or boundary count")
    matches = 0
    representatives = {}
    for name, counts, rings in designs(side):
        if any(a is not None and a != b for a,b in zip(observed,counts)):
            continue
        matches += 1
        h = len(rings)-1
        if h in representatives:
            continue
        reading = measure(rings)
        assert (reading.area,reading.boundary,reading.interior) == counts
        representatives[h] = dict(family=name, rings=rings, **reading.report())
    return dict(max_side=side, matching_designs=matches,
                scope="finite constructive family; counts include rotated designs",
                holes_observed=sorted(representatives),
                witnesses=[representatives[h] for h in sorted(representatives)])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", type=int, default=10)
    parser.add_argument("--area", type=Fraction)
    parser.add_argument("--boundary", type=int)
    parser.add_argument("--interior", type=int)
    args=parser.parse_args()
    try:
        print(json.dumps(lookup(args.side,args.area,args.boundary,args.interior),indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()

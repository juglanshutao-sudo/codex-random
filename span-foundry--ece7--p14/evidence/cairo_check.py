"""Independent native-library coverage baseline. Optional dependency: Pycairo."""
import json
from pathlib import Path
import random
import sys
import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from span_foundry import evaluate


def rectangle_set(rng):
    rects = []
    for i in range(rng.randrange(35, 61)):
        x = rng.randrange(-26, 23)
        y = rng.randrange(-18, 16)
        rects.append([x, y, x + rng.randrange(12), y + rng.randrange(30)])
    return rects


def native(rects):
    return cairo.Region([cairo.RectangleInt(x, y, r-x, b-y) for x, y, r, b in rects if r > x and b > y])


def reference(region):
    pixels = set()
    for i in range(region.num_rectangles()):
        r = region.get_rectangle(i)
        pixels.update((x, y) for y in range(r.y, r.y+r.height) for x in range(r.x, r.x+r.width))
    perimeter = sum((x+dx, y+dy) not in pixels for x, y in pixels
                    for dx, dy in ((-1,0),(1,0),(0,-1),(0,1)))
    return pixels, perimeter


def main():
    rng = random.Random(20314)
    cases = 0
    for _ in range(75):
        a, b = rectangle_set(rng), rectangle_set(rng)
        # Keep disordered, duplicate raw scanlines in the import path.
        raw = [[y, h, [[x, w], [x, w]]] for x, y, w, h in b]
        for op, method in (("union","union"), ("intersection","intersect"),
                           ("difference","subtract"), ("xor","xor")):
            region = native(a)
            getattr(region, method)(native(b))
            pixels, perimeter = reference(region)
            doc = {"op": op, "args": [{"rects": a}, {"raw_bands": raw}]}
            result = evaluate(doc)
            actual = {(x,y) for y0,y1,runs in result["bands"] for x0,x1 in runs
                      for y in range(y0,y1) for x in range(x0,x1)}
            assert actual == pixels
            assert (result["area"], result["perimeter"]) == (len(pixels), perimeter)
            assert evaluate(result) == result
            cases += 1
    print(json.dumps(dict(cairo=cairo.cairo_version_string(), pycairo=cairo.version,
                          python=sys.version.split()[0], seed=20314, pairs=75, equal_cases=cases)))


if __name__ == "__main__":
    main()

"""Independent exhaustive integer check of the crop-origin change of basis."""
from itertools import product
import json

def probe():
    cases = 0
    for x0, x1, y0, y1 in product(range(1, 6), repeat=4):
        sx, sy = (1 if x1 >= x0 else -1), (1 if y1 >= y0 else -1)
        for x in range(1, abs(x1-x0)+2):
            for y in range(1, abs(y1-y0)+2):
                old = (x0+sx*(x-1), y0+sy*(y-1))
                measured = (3+2*(old[0]-4)-(old[1]-2), 7+(old[0]-4)+3*(old[1]-2))
                rx, ry = 1+sx*(4-x0), 1+sy*(2-y0)
                predicted = (3+2*sx*(x-rx)-sy*(y-ry), 7+sx*(x-rx)+3*sy*(y-ry))
                assert measured == predicted
                cases += 1
    return {"image": [5, 5], "ordered_sections": 625, "pixel_checks": cases, "mismatches": 0}

if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))

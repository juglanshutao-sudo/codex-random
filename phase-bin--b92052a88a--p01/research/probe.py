"""V0 probe: exact rational arithmetic on a uniform population on [-2,2]."""
from fractions import Fraction as F
import json

def probe(phase):
    cells = []
    for k in range(-3, 4):
        q = k + phase
        p = max(F(0), min(F(2), q + F(1, 2)) - max(F(-2), q - F(1, 2))) / 4
        if p:
            cells.append((q, p))
    mean = sum(q * p for q, p in cells)
    vq = sum((q - mean)**2 * p for q, p in cells)
    vx = F(4, 3)
    return {"phase": str(phase), "masses": [[str(q), str(p)] for q,p in cells],
            "true_variance": str(vx), "raw_bias": str(vq-vx),
            "corrected_bias": str(vq-F(1, 12)-vx)}

if __name__ == "__main__":
    print(json.dumps([probe(F(0)), probe(F(1, 2))], indent=2))

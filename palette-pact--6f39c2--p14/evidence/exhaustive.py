"""Independent Cartesian oracle using Decimal luminance, for small themes only."""
import itertools
import json
import sys
from decimal import Decimal as D, localcontext
from functools import lru_cache


@lru_cache(maxsize=2048)
def lum(color):
    with localcontext() as ctx:
        ctx.prec = 65
        channels = [D(int(color[i:i+2], 16)) / 255 for i in (1, 3, 5)]
        linear = [c / D("12.92") if c <= D("0.04045")
                  else ((c + D("0.055")) / D("1.055")) ** D("2.4")
                  for c in channels]
        return sum(c * D(w) for c, w in zip(linear, ("0.2126", "0.7152", "0.0722")))


def exhaustive(theme):
    tokens = theme["tokens"]
    names = sorted(tokens)
    domains = []
    for name in names:
        t = tokens[name]
        colors = [t["original"]] + ([] if t.get("locked") else t.get("candidates", []))
        domains.append(sorted({c.lower() for c in colors}))
    best = None
    tried = feasible = 0
    for values in itertools.product(*domains):
        tried += 1
        m = dict(zip(names, values))
        for e in theme["edges"]:
            lo, hi = sorted([lum(m[e["a"]]), lum(m[e["b"]])])
            if hi + D(".05") < D(str(e["min"])) * (lo + D(".05")):
                break
        else:
            feasible += 1
            cost = 0
            for name, color in m.items():
                t = tokens[name]
                cost += t.get("weight", 1) * sum(
                    (int(color[i:i+2], 16) - int(t["original"][i:i+2], 16)) ** 2
                    for i in (1, 3, 5))
            if best is None or (cost, values) < best:
                best = cost, values
    return {"tried": tried, "feasible": feasible, "cost": best[0] if best else None,
            "colors": dict(zip(names, best[1])) if best else None}


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as source:
            theme = json.load(source)
        print(json.dumps({"path": path, **exhaustive(theme)}, sort_keys=True))

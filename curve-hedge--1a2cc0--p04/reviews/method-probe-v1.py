"""Freeze both portfolios, then move the sine-squared holdout to the other key interval."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from curve_hedge import run
from sweep import cases


def base(t, curve):
    if t <= curve[0][0]:
        return curve[0][1]
    for (a, x), (b, y) in zip(curve, curve[1:]):
        if t <= b:
            return x+(y-x)*(t-a)/(b-a)
    return curve[-1][1]


def price(flows, curve, left, right, shock_bp):
    def pv(t, c):
        hump = math.sin(math.pi*(t-left)/(right-left))**2 if left<t<right else 0
        return c*math.exp(-t*(base(t, curve)+hump*shock_bp/10000))
    return math.fsum(pv(t,c) for t,c in flows)


def main():
    print("curve,menu,interval,shock_bp,duration_pvbp,key_rates_pvbp")
    counts = {}
    for curve, menu, doc in cases():
        result = run(doc)
        if result["positions"]["key_rates"]["status"] != "matched":
            continue
        for bounds in ((1,5),(5,12)):
            counts.setdefault(bounds, [0, 0])
            for shock_bp in doc["shock_bp"]:
                if not shock_bp:
                    continue
                curve_nodes = doc["base_curve"]
                l = price(doc["liabilities"], curve_nodes, *bounds, shock_bp)
                pvbp = []
                for name in ("duration", "key_rates"):
                    face = result["positions"][name]["face_amounts"]
                    a = price(zip(doc["assets_years"],face), curve_nodes, *bounds, shock_bp)
                    pvbp.append(1e4*(a-l)/result["liability_pv0"])
                counts[bounds][0] += abs(pvbp[1]) > abs(pvbp[0])+1e-8
                counts[bounds][1] += 1
                if shock_bp == 100 and curve == "rising":
                    print(curve, menu, bounds, shock_bp, *pvbp, sep=" | ")
    print("absolute-reversal counts by interval", counts)


if __name__ == "__main__":
    main()

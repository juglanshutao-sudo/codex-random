"""用独立的十进制定点尺寸和解析形状公式，对公开 CLI 做边界复算。"""
import json
import subprocess
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parents[1]
d = Decimal

def cli(file, area, aspect, web, thickness):
    p = subprocess.run(["node", "check.js", "examples/"+file, "--area", str(area),
                        "--aspect", str(aspect), "--web", str(web),
                        "--thickness", ",".join(map(str, thickness))],
                       cwd=root, capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), p.stderr
    return json.loads(p.stdout, parse_float=Decimal)

def case(label, area, aspect):
    # Closed forms depend only on dimensions in examples/critical-window.gbr.
    diameter, short, long = map(d, (".4", ".26", "1.04"))
    circle_bound = diameter / 4 / area if area else d("Infinity")
    rect_area_bound = short * long / (2 * (short + long)) / area if area else d("Infinity")
    width_bound = short / aspect if aspect else d("Infinity")
    bound = min(circle_bound, rect_area_bound, width_bound,
                diameter / aspect if aspect else d("Infinity"))
    limiting = [1, 2] if bound == circle_bound else [3]
    delta = d(".000001")
    ts = [bound - delta, bound, bound + delta]
    result = cli("critical-window.gbr", area, aspect, d(".12"), ts)
    inv = result["releaseLimit"]
    assert abs(inv["maxMm"] - bound) < d("1e-14")
    assert [f["n"] for f in inv["limiting"]] == limiting
    assert [f["line"] for f in inv["limiting"]] == ([9, 10] if limiting == [1, 2] else [12])
    assert [s["releaseFailures"] for s in result["scenarios"]] == [0, 0, len(limiting)]
    assert inv["thickestCandidateMm"] == bound and len(result["pairs"]) == 1
    return dict(case=label, area_min=area, aspect_min=aspect, analytical_mm=bound,
                cli_limit_mm=inv["maxMm"], limits=inv["limiting"], test_thickness_mm=ts,
                release_failures=[s["releaseFailures"] for s in result["scenarios"]],
                structural_pairs=result["pairs"])

out = [case("area from two circular flashes", d(1), d(1)),
       case("aspect from narrow rectangle", d("0.5"), d(2))]
coupon = cli("coupon-F_Paste.gbr", d(".66"), d("1.5"), d(".12"),
             [d(".098484"), d(".098485")])
bound = d(".26") / 4 / d(".66")
assert abs(coupon["releaseLimit"]["maxMm"] - bound) < d("1e-14")
assert [s["releaseFailures"] for s in coupon["scenarios"]] == [0, 15]
out.append(dict(case="CAD export around area boundary", analytical_mm=bound,
                test_thickness_mm=[s["t"] for s in coupon["scenarios"]],
                release_failures=[s["releaseFailures"] for s in coupon["scenarios"]],
                limits=[(f["n"],f["line"]) for f in coupon["releaseLimit"]["limiting"]],
                fixed_thin_pairs=len(coupon["pairs"])))
print(json.dumps(out, default=str, indent=2))

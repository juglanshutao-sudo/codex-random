"""Original sampled line drawing. Rebuild postcard.json next to this file."""
from math import cos, exp, pi, sin
from pathlib import Path
import json


def ridge(level):
    pts = []
    for k in range(57):
        x = 12 + k * 2.15
        z = (13 * exp(-((x - 54) / 22) ** 2) + 11 * exp(-((x - 94) / 14) ** 2))
        y = 53 + (level - 5) * 3.4 - z * (1 - level * .045) + 2.1 * sin(x / 13 + level / 5)
        pts.append([round(x, 2), round(y, 2)])
    return {"id": f"ridge-{level:02}", "locked": False, "points": pts}


def stroke(name, coords, lock):
    return {"id": name, "locked": lock, "points": coords}


def generate():
    coastline = [ridge(i) for i in [6, 0, 9, 3, 1, 7, 2, 8, 4, 5]]
    coastline.extend([stroke("scale", [[12, 82], [18, 82], [18, 81], [24, 81]], True)])
    sun = [[round(104 + 4.5 * cos(2*pi*n/48), 2),
            round(18 + 4.5 * sin(2*pi*n/48), 2)] for n in range(49)]
    marks = [stroke("sun", sun, True), stroke("beacon", [[56, 24], [58, 20], [60, 24]], True),
             stroke("scale-cap", [[25, 80], [25, 83]], False),
             stroke("bearing", [[102, 81], [116, 81], [114, 79]], True)]
    return {"format": "plot-route/1", "title": "潮线 07 · 双笔海岸明信片",
            "page_mm": [148, 100], "start_mm": [0, 0], "finish_mm": [0, 0],
            "layers": [{"id": "soundings", "color": "#184b53", "width_mm": .45, "strokes": coastline},
                       {"id": "survey", "color": "#aa4c37", "width_mm": .55, "strokes": marks}]}


if __name__ == "__main__":
    target = Path(__file__).with_name("postcard.json")
    target.write_text(json.dumps(generate(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

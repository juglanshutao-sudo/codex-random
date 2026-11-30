"""Refresh the six measured chart configurations in the conversation fragment."""

from __future__ import annotations

import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TIME_WINDOW_HOURS = 5
START = "<!-- measured-configs-start -->"
END = "<!-- measured-configs-end -->"


def unpack(signal):
    curve = signal["phaseCurve"]
    counts = signal["phaseCounts"]
    assert len(curve) == len(counts) and all(count > 0 for count in counts)
    rows = [
        [round(phase * 24, 8), flux, count]
        for (phase, flux), count in zip(curve, counts)
        if abs(phase * 24) <= TIME_WINDOW_HOURS
    ]
    assert len(rows) > 12 and all(a[0] < b[0] for a, b in zip(rows, rows[1:]))
    return rows


def padded_domain(fluxes):
    low, high = min(fluxes), max(fluxes)
    span = high - low
    assert span > 0
    magnitude = 10 ** math.floor(math.log10(span))
    step = magnitude / 4
    return [
        math.floor((min(0, low) - span * 0.04) / step) * step,
        math.ceil((max(0, high) + span * 0.04) / step) * step,
    ]


def build():
    results = json.loads((ROOT / "results.json").read_text())
    signals = sorted(results["signals"], key=lambda s: s["periodDays"])
    assert len(signals) == 3 and all(s["passesChecks"] for s in signals)
    folded = [unpack(signal) for signal in signals]
    shared = padded_domain([row[1] for rows in folded for row in rows])
    blocks = []
    for letter, signal, rows in zip("bcd", signals, folded):
        local = padded_domain([row[1] for row in rows])
        for mode, bounds in [("shared", shared), ("detail", local)]:
            selected = f"{letter}-{mode}"
            scale = "三颗行星共用纵轴" if mode == "shared" else "纵轴按所选行星缩放"
            config = {
                "id": "kepler18-observed-fold",
                "title": f"Kepler-18 {letter} 叠加凌日曲线",
                "showHeader": False,
                "description": f"Kepler-18 {letter}　·　实测周期 {signal['periodDays']:.5f} 天　·　{scale}",
                "summary": f"各次凌日按测得周期对齐后，在相同时间段取平均。平均盒形深度为 {signal['depthPpm']:.0f} ppm。",
                "height": 240,
                "columns": ["距凌日中心（小时）", "亮度变化（ppm）", "曝光次数"],
                "rows": rows,
                "spec": {
                    "type": "line",
                    "x": "距凌日中心（小时）",
                    "y": "亮度变化（ppm）",
                    "xLabel": "距凌日中心（小时）",
                    "yLabel": "亮度变化（ppm）",
                    "xScale": "linear",
                    "xDomain": [-TIME_WINDOW_HOURS, TIME_WINDOW_HOURS],
                    "yDomain": bounds,
                    "showLegend": False,
                    "startAtZero": False,
                    "referenceLines": [{"axis": "y", "value": 0, "label": "基线"}],
                },
            }
            payload = json.dumps(config, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            blocks.append(
                f'<script type="application/json" data-viz-chart data-selection="{selected}">\n'
                f"{payload}\n</script>"
            )
    fragment = ROOT / "kepler-folds.html"
    existing = fragment.read_text()
    before, after = existing.split(START)
    _, after = after.split(END)
    fragment.write_text(before + START + "\n" + "\n".join(blocks) + "\n  " + END + after)


if __name__ == "__main__":
    build()

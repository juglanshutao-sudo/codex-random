"""Send a single unit impulse to the same convolution engine used in the score."""
import json

import numpy as np

from acoustics import RATE, ROOT, impulse, project, spaces


def measure(room):
    ir = project(np.array([1.0]), impulse(room))
    early = ir[:round(room["late_ms"] * RATE / 1000)]
    peaks = [[round(float(n) * 1000 / RATE, 3) for n in np.where(abs(ch) > .05)[0]] for ch in early.T]
    late = ir[len(early):]
    energy = np.cumsum(np.sum(late[::-1] ** 2, axis=1))[::-1]
    edc = 10 * np.log10(np.maximum(energy / energy[0], 1e-18))
    indexes = np.where((edc <= -5) & (edc >= -25))[0]
    slope = np.polyfit(indexes / RATE, edc[indexes], 1)[0]
    return {"early_peaks_ms_LR": peaks, "diffuse_T20_extrapolated_s": round(-60 / slope, 3),
            "last_50ms_peak_dBFS": round(20 * np.log10(np.max(abs(ir[-RATE//20:]))), 2)}


if __name__ == "__main__":
    results = {name: measure(room) for name, room in spaces().items()}
    corridor, empty = results["passage"], results["vacancy"]
    assert min(x[0] for x in corridor["early_peaks_ms_LR"]) < 100
    assert min(x[0] for x in empty["early_peaks_ms_LR"]) > 150
    assert empty["diffuse_T20_extrapolated_s"] - corridor["diffuse_T20_extrapolated_s"] > .45
    assert all(r["last_50ms_peak_dBFS"] < -60 and r["early_peaks_ms_LR"][0][0] != r["early_peaks_ms_LR"][1][0] for r in results.values())
    result = json.dumps(results, indent=2) + "\n"
    (ROOT / "evidence" / "v0.json").write_text(result)
    print(result, end="")

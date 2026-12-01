"""V0 paired demonstration: identical drop itinerary, with only fill changed."""
import json
from pathlib import Path

import numpy as np

from acoustics import parameters, save_wav, voice

BASE = Path(__file__).resolve().parent


def probe():
    scene = json.loads((BASE / "scene.json").read_text())
    v = scene["vessels"][0]
    rate = scene["sample_rate"]
    audio = []
    rows = []
    for fill in [0.08, 0.86]:
        chunk = np.zeros(rate * 3)
        for i, contact in enumerate([0.06, 0.50, 0.97]):
            params = parameters(v, fill, 0.75, contact)
            direct = voice(v, fill, 0.75, contact, 802 + i, rate)
            start = int((0.14 + 0.95 * i) * rate)
            count = min(len(chunk) - start, len(direct))
            chunk[start:start+count] += direct[:count]
            tail = direct[round(rate * 0.15):round(rate * 0.25)]
            rows.append(dict(fill=fill, selector=contact, **params, late_rms=float(np.sqrt(np.mean(tail**2)))))
        audio.append(chunk)
    assert rows[0]["late_rms"] > 4 * rows[3]["late_rms"]
    assert [x["contact"] for x in rows] == ["wall","wall","water","wall","water","water"]
    save_wav(BASE/"evidence"/"paired-fill.wav", np.concatenate(audio) * 1.7, rate)
    (BASE/"evidence"/"paired-fill.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(f"Same three arrivals; low/high fill wall tail RMS ratio {rows[0]['late_rms']/rows[3]['late_rms']:.2f}; centre impact switches contact.")


if __name__ == "__main__":
    probe()

"""V0 test of perimeter gain, seed replay and confinement; run from project root."""
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from growth import MOLDS, Settings, evolution, perimeter

def trial():
    s = Settings()
    times = (0, 120, 240, 360)
    frames = evolution(s, times)
    replay = evolution(s, times)
    data = [{"time": t, "nodes": len(p), "length": round(perimeter(p), 3),
             "max_radius_fraction": round(float(np.linalg.norm(p/MOLDS[s.mold], axis=1).max()), 5)}
            for t, p in frames.items()]
    assert len(frames[360]) > 2*len(frames[0])
    assert all(np.array_equal(p, replay[t]) for t,p in frames.items())
    assert max(row["max_radius_fraction"] for row in data) <= 1
    return data

if __name__ == "__main__":
    print(json.dumps(trial(), indent=2))

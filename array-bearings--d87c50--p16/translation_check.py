"""Re-run the independent reviewer's V1 translation probe on stored pressure."""
import json
import sys
from pathlib import Path

import numpy as np

from model import scan

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidence/classroom")
config = json.loads(Path("examples/classroom.json").read_text())
shift = np.array([.017, .023])
angles = np.arange(-180, 180)
for scene in config["scenes"]:
    p = np.load(out / scene["id"] / "pressure.npy")
    pos = np.array(config["arrays"][scene["array"]], dtype=float)
    for integer in [False, True]:
        curves = [scan(p, m, angles, config["speed_m_s"], scene["fs_hz"], integer)
                  for m in (pos, pos + shift)]
        error = abs(curves[1] - curves[0]).max() / curves[0].max()
        peaks = [angles[np.isclose(y, y.max(), rtol=1e-12, atol=0)] for y in curves]
        print(scene["id"], "integer" if integer else "fractional",
              f"relative curve difference {error:.3g}",
              f"maximizers {peaks[0][0]}…{peaks[0][-1]} ({len(peaks[0])} grid points) -> "
              f"{peaks[1][0]}…{peaks[1][-1]} ({len(peaks[1])} grid points)")
        assert error < 2e-12 and np.array_equal(*peaks)

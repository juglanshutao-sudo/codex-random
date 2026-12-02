"""V0 scalar experiment, independent of SVG/PDF libraries."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import Eye, layout, project, unproject, visible

faces = layout({'width_mm': 800, 'steps': [[160, 260], [50, 280], [180, 250]]})
eye = Eye(230, 650, 20)
heights = visible(faces, eye)
error = max(abs(a-b) for f in faces for point in [(0, 0), (98, 41), (f.width, f.rise)]
            for a, b in zip(point, unproject(f, eye, *project(f, eye, *point))))
assert heights[0] == 160 and heights[1] == 0 and 0 < heights[2] < 180
assert error < 1e-9
print(json.dumps({'visible_height_mm': heights, 'max_roundtrip_error_mm': error}))

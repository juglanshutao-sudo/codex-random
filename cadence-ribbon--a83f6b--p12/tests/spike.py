"""Small reproducible V0 measurement. Run from the project directory."""
import json
from clockwork import frame_at

result = []
for beat in (0, 8, 16, 24, 32):
    baseline = frame_at(beat, 32, 0, 16)
    ribbon = frame_at(beat, 32, 1.5, 16)
    result.append(dict(beat=beat, baseline=baseline, ribbon=ribbon, lag_ms=round((ribbon-baseline)/44.1, 3)))
print(json.dumps(result, indent=2))

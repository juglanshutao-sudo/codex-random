"""Tiny finite, sliding strip over a 17-column tagged print. Emits complete readings."""
import json

n, slit, width = 3, 2, 17
paper = [chr(65 + x // slit % n) for x in range(width)]
# Draw clear windows on an oversized physical strip, then translate the strip.
period = n * slit
holes = {x + dx for x in range(-period, width + period, period) for dx in range(slit)}
readings = []
for offset in range(period + 1):
    indices = [x for x in range(width) if x - offset in holes]
    readings.append({"shift_px": offset, "visible_x": indices,
                     "visible_labels": "".join(paper[x] for x in indices)})
for phase in range(n):
    assert set(readings[phase * slit]["visible_labels"]) == {chr(65 + phase)}
assert readings[0]["visible_x"] == readings[-1]["visible_x"]
assert set(readings[1]["visible_labels"]) == {"A", "B"}
print(json.dumps({"width": width, "slit": slit, "paper": "".join(paper),
                  "readings": readings}, indent=2))

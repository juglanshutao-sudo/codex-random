"""Measure coverage on constant fields, before coupling the model to image paths."""
import json
import numpy as np

pitch, nib = .8, .36
angles = [20, 107, 63]
extent = 48
ranks = [int(f'{i:04b}'[::-1], 2) for i in range(16)]
grid = (np.arange(1200) + .5) * extent / 1200
x, y = np.meshgrid(grid, grid)
ratio = nib / pitch
capacity = 1 - (1 - ratio)**len(angles)
rows = []
for darkness in [0, .1, .25, .5, .75, .9, 1]:
    coverage = np.zeros(x.shape, dtype=bool)
    for i, angle in enumerate(np.deg2rad(angles)):
        across = (-np.sin(angle)*x + np.cos(angle)*y) / pitch + .27*i
        line = np.rint(across).astype(int)
        threshold = 1 - (1 - ratio)**i + (1-ratio)**i * ratio * (np.take(ranks, (line+i*5)%16) + .5)/16
        coverage |= (np.abs(across-line) <= ratio/2) & (threshold <= darkness*capacity)
    rows.append({'darkness': darkness, 'target': round(darkness*capacity, 5), 'measured': round(float(coverage.mean()), 5)})
print(json.dumps(rows, indent=2))
assert max(abs(r['target']-r['measured']) for r in rows) < .025

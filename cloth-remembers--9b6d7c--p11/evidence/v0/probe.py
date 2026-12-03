"""Independent 20 px/mm asymmetrical coupon. Re-run from this folder."""
from pathlib import Path
import csv
import numpy as np
from scipy.ndimage import distance_transform_edt

out = Path(__file__).parent
y, x = np.mgrid[:500, :900] / 20
# A broken bowl arc and an offset stitch have no vertical symmetry.
r = np.hypot((x - 15) / 1.1, y - 13)
distance = np.minimum(np.where(x < 20, abs(r - 8), 50), np.hypot(x - 31, y - 6))
clipped_male = distance <= 1.0
clipped_cavity = distance <= 1.32
clipped_clearance = distance_transform_edt(clipped_cavity)[clipped_male].min() / 20
# Expand a common raster centreline in every direction, including its ends.
centre = ((abs(r - 8) < 0.05) & (x < 20)) | (np.hypot(x - 31, y - 6) < 0.04)
distance = distance_transform_edt(~centre) / 20
male = distance <= 1.0
cavity = distance <= 1.32
upper = cavity[:, ::-1]
rows = [['clipped_arc_end', int(clipped_male.sum()), 0, round(float(clipped_clearance), 3)]]
for name, returned in [('turned', upper[:, ::-1]), ('unturned', upper),
                       ('shift_1mm', np.roll(upper[:, ::-1], 20, axis=1))]:
    rows.append([name, int(male.sum()), int((male & ~returned).sum()),
                 round(float(distance_transform_edt(returned)[male].min() / 20), 3)])
with (out / 'readings.csv').open('w') as f:
    writer = csv.writer(f)
    writer.writerow(['assembly','raised_pixels','outside_socket_pixels','smallest_inside_mm'])
    writer.writerows(rows)
assert rows[1][2] == 0 and rows[1][3] >= 0.30 and all(row[2] > 0 for row in rows[2:])
print(rows)

"""V0 optical-density and field-border experiment. Run from project root."""
import json
from pathlib import Path
import numpy as np
import tifffile

def drops(patch):
    return np.median(patch.reshape(-1, 3), axis=0)

base = np.array([.8, .55, .3]); density = -np.log10((base / 2) / base)
assert np.allclose(density, .301030, atol=1e-6)
raw = tifffile.imread(Path('examples/field/10-1.tif')) / 65535
left = drops(raw[16:22, 80:132]); right = drops(raw[17:22, 570:635])
print(json.dumps({'half_base_density': density.tolist(), 'field_border_A': left.tolist(),
 'field_border_B': right.tolist(), 'field_pair_difference_OD': np.abs(np.log10(left/right)).tolist()}, indent=2))

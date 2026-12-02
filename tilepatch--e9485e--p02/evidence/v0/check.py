"""Cost-only spike. No archive implementation."""
from collections import Counter
from hashlib import sha256
from importlib import metadata, util
from pathlib import Path
import random
import struct

import numpy as np

row = [0, 1, 2, 3, 4, 5, 6, 32767]
diff = [v - prev for prev, v in zip([0] + row[:-1], row)]
zz = [2*d if d >= 0 else -2*d-1 for d in diff]
low = sum((z & 3) << (2*i) for i,z in enumerate(zz))
encoded = struct.pack('<BBHHHH', 1, 2, 1, low, 7, zz[7] >> 2)
assert encoded.hex(' ') == '01 02 01 00 a8 aa 07 00 fc 3f'
print('golden bytes:', encoded.hex(' '))

def horizontal_cost(tile):
    h,w = tile.shape
    prev = np.zeros_like(tile)
    prev[:, 1:] = tile[:, :-1]
    diff = ((tile.astype(np.int64) - prev.astype(np.int64) + 32768) % 65536) - 32768
    residuals = np.where(diff >= 0, 2*diff, -2*diff-1)
    costs = [(4 + (h*w*b + 7)//8 + 4*int((residuals >= 2**b).sum()), b) for b in range(17)]
    return min(costs)

p = Path(util.find_spec('matplotlib').origin).parent/'mpl-data/sample_data/jacksboro_fault_dem.npz'
with np.load(p,allow_pickle=False) as archive:
    z = archive['elevation'][:32,:32].astype(np.int64)
print('Matplotlib', metadata.version('matplotlib'), 'npz sha256',sha256(p.read_bytes()).hexdigest())
print('one 32x32 Jacksboro tile; injected_pct realized_changes min_horizontal_cost, width, raw_bytes')
for pct in (0, 0.1, 1, 5, 25, 100):
    noisy=z.copy(); rng=random.Random(20260319)
    for r,c in np.ndindex(noisy.shape):
        u=rng.random(); v=rng.randrange(65536)
        if u < pct/100:
            noisy[r,c]=v
    print(pct, int((noisy!=z).sum()), horizontal_cost(noisy), 1+noisy.size*2)

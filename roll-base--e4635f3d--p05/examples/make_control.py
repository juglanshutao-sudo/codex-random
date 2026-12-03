"""Three deterministic teaching frames: known density, bad border, red sensor saturation."""
from pathlib import Path
import numpy as np
import tifffile

out = Path(__file__).parent / 'control'
y, x = np.mgrid[:120,:200]
base = np.array([.8,.55,.3]); rng = np.random.default_rng(42)
for no in range(1,4):
    # Optical wedge in three emulsions; lower third adds neutral reference steps.
    optical = np.stack([.05+1.25*x/200,.08+1.02*x/200,.1+.9*x/200],axis=-1)
    optical[y>75] = ((x[y>75]//20)/8)[:,None]
    optical[50:70,70:105] = np.log10(2)
    optical[:15] = 0
    trans = base*10**(-optical)*rng.normal(1,.002,(120,200,1))
    if no==2: trans[2:12,15:48,1] *= .58
    if no==3: trans[32:65,126:163,0] = 1
    tifffile.imwrite(out / f'C{no:02}.tif',np.rint(trans.clip(0,1)*65535).astype('uint16'),compression='deflate',photometric='rgb', metadata=None)

"""Compare a star aperture across two implementations on the public M67 plate."""
import json
import sys
from math import pi

import numpy as np
import sep
from astropy.io import fits
from photutils.geometry import circular_overlap_grid

image = np.ascontiguousarray(fits.getdata(sys.argv[1]), dtype=float)
x, y, r = 225.25, 254.125, 4.3
cut = image[248:261, 219:232]
weights = circular_overlap_grid(218.5-x, 231.5-x, 247.5-y, 260.5-y, 13, 13, r, 1, 1)
external, _, flag = sep.sum_circle(image, [x], [y], r, subpix=0)
raw = float((weights * cut).sum())
print(json.dumps(dict(plate="M67 07HH", center=[x, y], radius=r, observed=raw,
    sep_exact=float(external[0]), abs_difference=abs(raw-float(external[0])),
    area_error=abs(float(weights.sum())-pi*r*r), sep_flag=int(flag[0])), indent=2))

"""Independent, deterministic forward detector model. All counts are synthetic."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primary_fits import write_image


def make(dest):
    dest.mkdir(parents=True, exist_ok=False)
    y, x = np.mgrid[:24, :32]
    bias = 89 + 1.5*(x % 3) + y/8
    rate = 0.1 + (x + 3*y)/32
    response = 0.60 + (x + y)/60
    response[1, 2] = 0                # dead response
    permanent = (x == 1) & (y == 1)  # observer's static mask
    blank_bias = (x == 3) & (y == 1)
    saturated_flat = (x == 4) & (y == 1)
    illuminated = (response > 0) & ~(permanent | blank_bias | saturated_flat)
    response /= np.median(response[illuminated])
    background = 13 + x/4 + y/10
    star = 400*np.exp(-((x-18)**2 + (y-12)**2)/(2*1.3**2))
    aperture = (x-18)**2 + (y-12)**2 <= 9
    manifest = {"saturation_adu": 60000, "mask": "bad.fits"}
    write_image(dest / "bad.fits", permanent, bitpix=8)
    for group, exposures in {"bias": [0, 0, 0], "dark": [10, 20, 35],
                             "flat": [2, 4, 7], "science": [20, 40]}.items():
        items = []
        for i, t in enumerate(exposures):
            if group == "bias":
                frame = bias + (i-1)*0.25
                frame[blank_bias] = np.nan
            elif group == "dark":
                frame = bias + rate*t
            elif group == "flat":
                frame = bias + rate*t + response*[1500, 870, 2300][i]
                frame[saturated_flat] = 60000
                frame[1,2] = bias[1,2] + rate[1,2]*t
            else:
                frame = bias + rate*t + response*(star+background)*(t/20)
                frame[1,5] = 60000
                frame[1,6] = np.nan
            name = f"{group}-{i+1}.fits"
            write_image(dest / name, frame, metadata={"EXPTIME": t, "FILTER": "V",
                                                       "INSTRUME": "SYNTHETIC"})
            items.append({"path": name, "exposure_s": t})
        manifest[group] = items
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    np.savez(dest / "truth.npz", science=star+background, aperture=aperture,
             stars=star, sky=background, bias=bias, rate=rate, flat=response)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path)
    make(p.parse_args().destination)

"""Verify the actual CLI against SciPy quadrature on the two public source tables."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from scipy.integrate import quad

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('relab',type=Path)
ap.add_argument('oli',type=Path)
args = ap.parse_args()


def command(*args):
    return subprocess.check_output([sys.executable, '-B', *map(str,args)], text=True)


with tempfile.TemporaryDirectory() as d:
    temp = Path(d)
    command(ROOT/'examples/import_relab.py', args.relab, temp/'library')
    base = [ROOT/'passband.py',temp/'library/relab.hdr','--source-bands',temp/'library/assumed-widths.csv']
    (temp/'rsr.csv').write_text(command(ROOT/'examples/import_oli.py',args.oli))
    (temp/'fwhm.csv').write_text(command(ROOT/'examples/import_oli.py',args.oli,'--gaussian'))
    curve_output = json.loads(command(*base,'--response-curves',temp/'rsr.csv'))['spectra'][0]['bands']
    gaussian_output = json.loads(command(*base,temp/'fwhm.csv'))['spectra'][0]['bands']

# Independently parse both source tables. Split the integration at each response knot.
spectrum = np.loadtxt(args.relab, skiprows=1, max_rows=226)
blocks = args.oli.read_text().split(';; BAND ')[1:]
for band, curved, gaussian in zip((1,8), curve_output, gaussian_output):
    lines = blocks[band-1].splitlines()[1:]
    knots = np.array([list(map(float,line.split()[:2])) for line in lines if line.strip()])
    x, y = knots.T
    masses = []
    for center, value in spectrum:
        lo, hi = max(center-5, x[0]), min(center+5, x[-1])
        if lo < hi:
            w = quad(lambda wl: np.interp(wl,x,y),lo,hi,points=x[(lo<x)&(x<hi)])[0]
            masses.append((w, value))
    ref = sum(w*v for w,v in masses)/sum(w for w,v in masses)
    err = abs(curved['value'] - ref)
    print(f"OLI-{band} | {len(x)} | {x[0]:g}–{x[-1]:g} | {gaussian['center_nm']:.6f} | "
          f"{gaussian['fwhm_nm']:.6f} | {curved['value']:.12f} | {gaussian['value']:.12f} | "
          f"{curved['value'] - gaussian['value']:+.12f} | {err:.3g}")
    assert err < 2e-12 and curved['status'] == 'full'

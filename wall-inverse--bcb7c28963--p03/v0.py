"""Construct an exact one-frequency equivalence curve without a fitting grid."""
import argparse
from pathlib import Path

import numpy as np

from thermal import LENGTH, SAMPLES, amplitude, write_csv


def run(out):
    rows = []
    for name, (true_k, true_c) in SAMPLES.items():
        target = amplitude(true_k, true_c, 24)
        for ratio in np.geomspace(.55, 1.7, 25):
            diffusivity = ratio*true_k/(true_c*1e6)
            # Absolute value of sinh((1+i)b) from its real components.
            b = LENGTH*np.sqrt(np.pi/(24*3600*diffusivity))
            k = target*LENGTH*np.sqrt(np.sinh(b)**2+np.sin(b)**2)/(np.sqrt(2)*b)
            c = k/(diffusivity*1e6)
            rows.append(dict(sample=name, k=k, c=c, diffusivity_ratio=ratio,
                             in_box=int(.12<=k<=1.8 and .35<=c<=2.8),
                             relative_24h=amplitude(k,c,24)/target-1,
                             flux_6h=amplitude(k,c,6), flux_3h=amplitude(k,c,3)))
    write_csv(out/"equivalence.csv", rows)
    retained = [r for r in rows if r['in_box']]
    worst = max(abs(r['relative_24h']) for r in retained)
    spans = {}
    for name in SAMPLES:
        predictions = [r['flux_6h'] for r in retained if r['sample']==name]
        spans[name] = max(predictions)/min(predictions)
    print(f"V0: {len(retained)} in-box alternatives, max single-tone relative error {worst:.3g}")
    print("Range ratios at 6h:", spans)
    if worst > 1e-12 or min(spans.values()) <= 1.2:
        raise AssertionError("Equivalence-ridge feasibility thresholds failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    run(parser.parse_args().out)

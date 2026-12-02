"""Independent reference. Optional dependency: orix==0.15.0."""
import csv
from pathlib import Path
import sys

import numpy as np
import orix
from orix.quaternion import Orientation, symmetry

from rotations import bunge, disorientation


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: python verify_orix.py OUTPUT.csv')
    data = np.loadtxt(Path(__file__).parent / 'data/sdss.ang')
    angles = data[:, :3]
    pairs = [(0, 0), (1, 2), (5, 6), (8, 9), (19, 20)]
    # Deterministic coverage at each height, including vertical and horizontal bonds.
    for index in range(0, len(data)-117, 107):
        for other in (index+1, index+117):
            if (other != index+1 or other//117 == index//117) and data[other, 7] == data[index, 7]:
                pairs.append((index, other))
    orientations = Orientation.from_euler(angles, symmetry=symmetry.O)
    first, second = np.array(pairs).T
    oracle = orientations[first].angle_with(orientations[second], degrees=True)
    observed = [disorientation(bunge(*angles[a]), bunge(*angles[b])) for a,b in pairs]
    raw = Orientation.from_euler(angles)
    baseline = raw[first].angle_with(raw[second], degrees=True)
    with open(sys.argv[1], 'w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['index_a','index_b','phase','raw_deg','orix_deg','our_deg','abs_delta_deg'])
        for (a,b), no_sym, ref, obs in zip(pairs, baseline, oracle, observed):
            writer.writerow([a,b,int(data[a,7]),no_sym,ref,obs,abs(ref-obs)])
    delta = np.max(np.abs(oracle - observed))
    print(f'orix {orix.__version__}, {len(pairs)} pairs, maximum absolute difference {delta:.12g} deg')
    if delta > 5e-6:
        raise SystemExit('independent reference mismatch')


if __name__ == '__main__':
    main()

"""Two independent calibration references. Run before the inventory experiment."""
import json
import numpy as np
from fold import GRID, Sites, angles, profile, rotate, vector


def calibration():
    corrected = rotate(vector(91.2, 43.1), vector(0, 0), -20)
    gold = (90.95256883715344, 23.103411670066617)
    estimated = angles(corrected)
    strikes = np.array([0., 180.])
    dips = np.array([45., 45.])
    # Geographic directions computed directly from sin/cos declination, inclination.
    sites = Sites(['A', 'B'], vector([90, 90], [29.25, -29.25]), strikes, dips)
    tau, *_ = profile(sites)
    expected = (1+np.abs(np.cos(np.deg2rad(2*45*(.65-GRID/100)))))/2
    return {'pmagpy_degrees': list(estimated),
            'max_gold_error_deg': float(np.max(np.abs(np.subtract(estimated, gold)))),
            'two_limb_analytic_error': float(np.max(np.abs(tau-expected))),
            'two_limb_peak_pct': int(GRID[np.argmax(tau)])}


if __name__ == '__main__':
    report = calibration()
    print(json.dumps(report, indent=2))
    assert report['max_gold_error_deg'] < 1e-10
    assert report['two_limb_analytic_error'] < 1e-12
    assert report['two_limb_peak_pct'] == 65

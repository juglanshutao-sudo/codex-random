"""Measure calibration transfer across star shape at fixed detector apertures."""
import argparse
import json
from pathlib import Path

import numpy as np

from experiment import CALIBRATORS, PHASES, WIDTHS, detector, response, write_table

FLUX = 10_000.0   # expected source electrons before the aperture
SKY = 30.0        # electrons / pixel
READ_SD = 3.0     # electrons / pixel


def transfer(out):
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    for width in WIDTHS:
        radii = (width, 1.5*width, 2.5*width)
        target_responses = [response(width, 2.5, phase, radii) for phase in PHASES]
        for beta in (1.8, 2.5, 4.765):
            for ratio in (.9, 1., 1.1):
                # Calibrate in the exact same apertures (pixels) used for the target.
                calibration = float(np.mean([response(width*ratio, beta, q, radii)
                                             for q in CALIBRATORS]))
                for phase, target in zip(PHASES, target_responses):
                    rows.append(dict(target_fwhm_px=width, target_beta=2.5, x_phase=phase[0],
                                     y_phase=phase[1], cal_to_target_fwhm=ratio, cal_beta=beta,
                                     target_response=target, calibration_response=calibration,
                                     bias_pct=100*(target/calibration-1)))
    write_table(out/'transfer.csv', rows)
    w = 3.
    selected = [row for row in rows if row['target_fwhm_px'] == w and
                row['x_phase'] == PHASES[1][0] and row['cal_to_target_fwhm'] == 1 and
                row['cal_beta'] in (1.8, 2.5)]
    star, weight = detector(w, 2.5, PHASES[1], (w, 1.5*w, 2.5*w), order=12)
    photon_mean = FLUX*star + SKY
    # Draw the same target observations for the two calibration rules.
    rng = np.random.default_rng(38601)
    n = 4000
    draws = []
    for _ in range(n//100):
        shape = (100, *star.shape)
        image = rng.poisson(photon_mean, size=shape) + rng.normal(0, READ_SD, size=shape)
        draws.extend(np.sum(image*weight, axis=(1, 2)))
    checks = []
    for row in selected:
        divisor = FLUX*row['calibration_response']
        trials = 100*(np.asarray(draws)/divisor-1)
        expected_sd = 100*np.sqrt(np.sum(weight**2*(photon_mean + READ_SD**2)))/divisor
        checks.append(dict(cal_beta=row['cal_beta'], seed=38601, trials=n,
                           expected_bias_pct=row['bias_pct'], sampled_bias_pct=float(trials.mean()),
                           expected_sd_pct=float(expected_sd), sampled_sd_pct=float(trials.std(ddof=1)),
                           mean_mcse_pct=float(expected_sd/np.sqrt(n))))
    (out/'noise.json').write_text(json.dumps(checks, indent=2)+'\n')
    print(f'{len(rows)} transfer cases, {n} paired synthetic exposures, seed 38601')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('results'))
    transfer(parser.parse_args().out)

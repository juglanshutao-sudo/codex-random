"""Render the response budget and one held-out calibration transfer slice."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def draw(folder):
    with (folder/'grid.csv').open() as stream:
        row = next(r for r in csv.DictReader(stream)
                   if r['fwhm_px']=='3.0' and r['beta']=='2.5' and r['x_phase']=='0.2'
                   and r['inner_fwhm']=='1.5')
    with (folder/'transfer.csv').open() as stream:
        table = [r for r in csv.DictReader(stream)
                 if r['target_fwhm_px']=='3.0' and r['x_phase']=='0.2']
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 4.2), layout='constrained')
    values = [100*float(row[k]) for k in ('aperture_fraction','continuum_response','pixel_response')]
    left.barh([2,1,0], values, color=['#27776f','#49738e','#334562'], height=.55)
    for y, val in zip([2,1,0], values):
        left.text(val-2, y, f'{val:.2f}%', va='center', ha='right', color='white')
    left.set(yticks=[2,1,0], yticklabels=['Aperture alone','After sky annulus','Pixel measurement'],
             xlabel='Fraction of injected flux (%)', xlim=(0,100), title='Flux budget')
    beta_grid = (1.8,2.5,4.765)
    ratios = (.9,1.,1.1)
    field = np.empty((3,3))
    for r in table:
        field[beta_grid.index(float(r['cal_beta'])), ratios.index(float(r['cal_to_target_fwhm']))] = float(r['bias_pct'])
    right.imshow(field, cmap='RdBu_r', vmin=-40, vmax=40)
    for (i,j), val in np.ndenumerate(field):
        right.text(j, i, f'{val:+.1f}%', ha='center', va='center',
                   color='white' if abs(val)>23 else '#16181c')
    right.set(xticks=range(3), xticklabels=['0.9','1.0','1.1'], yticks=range(3),
              yticklabels=[str(b) for b in beta_grid], xlabel='Calibrator / target FWHM',
              ylabel='Calibrator wing index β', title='Bias after calibration')
    fig.suptitle('Target β = 2.5   ·   FWHM = 3 pixels   ·   sky annulus = 1.5–2.5 FWHM')
    fig.savefig(folder/'flux-budget.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?', default=Path('results'))
    draw(parser.parse_args().folder)

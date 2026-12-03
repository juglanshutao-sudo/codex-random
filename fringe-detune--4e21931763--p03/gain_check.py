"""Unit-change counterexample from the V1 source review, with a direct matrix reference."""
import argparse
from pathlib import Path
import numpy as np
from experiment import write_csv
from optics import Settings, analyze, observe


def check(out):
    raw, truth, _ = observe(Settings(step=102., span=.12, harmonic=.14, noise=0))
    ref = analyze(raw, truth, 102)[0]
    rows = []
    for gain in (.25, 1., 4.):
        for offset in (0., 7.):
            frame = gain*raw+offset
            report = analyze(frame, truth, 102, intensity_unit=gain)[0]
            # Recompute the ratio from the full design matrix, independently of profile().
            t = np.arange(4)*np.deg2rad(report['step_hat_deg'])
            design = np.column_stack([np.ones(4), np.cos(t), np.sin(t)])
            flat = frame.reshape(4,-1)
            res = flat - design @ np.linalg.lstsq(design,flat,rcond=None)[0]
            scale = np.sqrt(np.mean(np.var(flat,axis=0)))
            direct_ratio = np.sqrt(np.mean(np.sum(res**2,axis=0)))/scale
            np.testing.assert_allclose(direct_ratio, report['residual_fraction'], atol=1e-12)
            for key in ['residual_fraction','step_hat_deg','near_optimal_width_deg','coverage',
                        'shared_circular_bias_rad','paired_gain_rad']:
                np.testing.assert_allclose(report[key], ref[key], atol=1e-10)
            np.testing.assert_allclose(report['profile_residual_rms'],gain*ref['profile_residual_rms'],atol=1e-12)
            rows.append(dict(gain=gain,offset=offset,step_deg=report['step_hat_deg'],
                             raw_rms=report['profile_residual_rms'],raw_less_than_point01=report['profile_residual_rms']<.01,
                             residual_fraction=direct_ratio,width_deg=report['near_optimal_width_deg'],
                             circular_bias_rad=report['shared_circular_bias_rad'],mask_count=report['valid_pixels']))
    out.parent.mkdir(parents=True,exist_ok=True)
    write_csv(out,rows)
    print(f'{len(rows)} gain/offset cases match direct matrix residual ratios; gain 1 to 4 crosses raw 0.01')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    check(p.parse_args().output)

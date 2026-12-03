"""Prefolding remanence followed by block yaw. All cases have the same known 100% truth."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from compass import DRAWS, SEED, analyze, site_rows, write_json, write_rows
from fold import Sites, diagnose, profile, rotate, simulate

TWISTS = (-45, -30, -20, -10, 0, 10, 20, 30, 45)


def yaw_blocks(sites, yaw_degrees):
    yaw = np.asarray(yaw_degrees)
    down = np.array([0., 0., 1.])
    return Sites(sites.ids, rotate(sites.obs, down, yaw),
                 (sites.strike+yaw) % 360., sites.dip.copy())


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, aggregate = [], []
    for mode in ('opposite', 'common'):
        for angle in TWISTS:
            statuses, peaks, oracle_peaks = Counter(), [], []
            for trial in range(100):
                initial = simulate('pre', SEED+trial)
                yaw = np.full(len(initial.ids), angle)
                if mode == 'opposite':
                    yaw[initial.strike == 180] *= -1
                tilted = yaw_blocks(initial, yaw)
                tau, *_ = profile(tilted)
                result = diagnose(tau)
                # Undo only the known synthetic yaw, including its effect on strike.
                restored = yaw_blocks(tilted, -yaw)
                oracle = diagnose(profile(restored)[0])
                statuses[result['status']] += 1
                if result['peak'] is not None:
                    peaks.append(result['peak'])
                oracle_peaks.append(oracle['peak'])
                rows.append(dict(mode=mode, yaw_at_strike0_deg=angle, trial=trial, seed=SEED+trial,
                                 status=result['status'], peak_pct=result['peak'], tau_max=result['tau_max'],
                                 support_low=result['bands'][0][0], support_high=result['bands'][-1][1],
                                 oracle_peak_pct=oracle['peak']))
                if mode == 'opposite' and angle == 30 and trial == 0:
                    sample = out/'opposite30'
                    sample.mkdir(exist_ok=True)
                    write_rows(sample/'sites.csv', site_rows(tilted))
                    write_rows(sample/'history.csv', (dict(site=name, original_strike_deg=strike,
                               block_yaw_deg=rotation, true_untilt_pct=100)
                               for name, strike, rotation in zip(initial.ids, initial.strike,yaw)))
                    analyze(tilted, sample, DRAWS, SEED+100000)
            aggregate.append(dict(mode=mode, yaw_at_strike0_deg=angle, trials=100,
                                  statuses=dict(statuses), resolved=len(peaks),
                                  median_peak_pct=float(np.median(peaks)) if peaks else None,
                                  resolved_range_pct=[min(peaks),max(peaks)] if peaks else None,
                                  oracle_range_pct=[min(oracle_peaks), max(oracle_peaks)]))
    write_rows(out/'trials.csv', rows)
    write_json(out/'results.json', aggregate)
    return aggregate


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    for result in run(args.out):
        print(result['mode'], result['yaw_at_strike0_deg'], result['statuses'],
              result['resolved_range_pct'], result['median_peak_pct'])

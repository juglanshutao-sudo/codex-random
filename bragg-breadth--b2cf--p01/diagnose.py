"""Post-registration diagnostics for a saved breadth experiment."""
import argparse
import csv
import gzip
from itertools import combinations
from math import cos, radians, sin
from pathlib import Path
from statistics import fmean, median

from bragg import angles_for_span, compare, peaks
from experiment import load_config, write_rows


def critical_offsets(cfg):
    amplitude = cfg['wavelength_nm'] * cfg['shape_factor'] / cfg['size_nm']
    for span in cfg['spans_deg']:
        angles = angles_for_span(span)
        theta = [radians(angle / 2) for angle in angles]
        points = [(sin(t), cos(t)) for t in theta]
        pairs = list(combinations(points, 2))
        # Equal-weight OLS from pairwise differences, independent of the width fitter.
        spread = sum((x-u)**2 for (x,y),(u,v) in pairs)
        if spread == 0:
            yield [span, None, None, None, None, None, None, None, 'degenerate_angles']
            continue
        c1 = sum((x-u)*(y-v) for (x,y),(u,v) in pairs) / spread
        c0 = fmean(y - c1*x for x, y in points)
        b_star = 1000 * amplitude / c0
        for factor in (0.999, 1.001):
            b = b_star * factor
            predicted = amplitude - b * .001 * c0
            rows = peaks(cfg, angles, 400, b, [(0, 0)] * len(angles))
            fit = compare(rows, cfg)['corrected']
            yield [span, c0, c1, b_star, factor, b, predicted, fit.intercept_rad, fit.reason]


def common_trials(cfg, folder):
    groups = {}
    chosen = (cfg['narrow_deg'], cfg['wide_deg'])
    with gzip.open(folder / 'trials.csv.gz', 'rt') as stream:
        for row in csv.DictReader(stream):
            span = float(row['span_deg'])
            if row['method'] != 'corrected' or span not in chosen:
                continue
            key = (float(row['strain_ue']), float(row['bias_mrad']), span)
            fits = groups.setdefault(key, {})
            trial = int(row['trial'])
            if trial in fits:
                raise ValueError('duplicate archived trial')
            fits[trial] = ((float(row['size_abs_nm']), float(row['strain_abs_ue']))
                           if row['reason'] == 'ok' else None)
    required = set(range(cfg['trials']))
    for strain in cfg['strain_ue']:
        for bias in cfg['bias_mrad']:
            narrow, wide = [groups[strain, bias, span] for span in chosen]
            if narrow.keys() != required or wide.keys() != required:
                raise ValueError('saved experiment lacks the full set of paired trial IDs')
            left = {i for i in required if narrow[i] is not None}
            right = {i for i in required if wide[i] is not None}
            both = sorted(left & right)
            matched = [median(fits[i][j] for i in both) if both else None
                       for fits in (narrow, wide) for j in (0, 1)]
            deltas = [median(wide[i][j] - narrow[i][j] for i in both) if both else None
                      for j in (0, 1)]
            yield [strain, bias, len(required), len(both), len(left-right), len(right-left),
                   len(required-left-right), *matched, *deltas]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, required=True, help='existing study directory')
    parser.add_argument('--out', type=Path, required=True, help='diagnostic output directory')
    args = parser.parse_args()
    cfg = load_config(args.study/'config.json')
    args.out.mkdir(parents=True, exist_ok=True)
    write_rows(args.out/'critical-offsets.csv',
               ['span_deg','c0','c1','critical_mrad','probe_factor','bias_mrad',
                'predicted_intercept_rad','measured_intercept_rad','status'], critical_offsets(cfg))
    write_rows(args.out/'common-valid.csv',
               ['strain_ue','bias_mrad','total','common_valid','narrow_only','wide_only',
                'neither_valid','common_narrow_d_med_nm','common_narrow_e_med_ue',
                'common_wide_d_med_nm','common_wide_e_med_ue',
                'paired_delta_d_med_nm','paired_delta_e_med_ue'], common_trials(cfg, args.study))


if __name__ == '__main__':
    main()

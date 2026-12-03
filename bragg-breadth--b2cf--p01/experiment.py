"""Replay one synthetic spectrum or run a paired design comparison."""
import argparse
from collections import Counter
import csv
from dataclasses import asdict
import gzip
import io
import json
from math import floor, inf, isfinite, radians, sin, ulp
from pathlib import Path
import sys

from bragg import angles_for_span, compare, disturbances, peaks

HERE = Path(__file__).resolve().parent
CONDITION = ['strain_ue', 'bias_mrad', 'span_deg', 'method']
FIT = ['reason', 'intercept_rad', 'slope_rad', 'size_nm', 'strain_ue_est']
PEAK = ['two_theta_deg', 'intrinsic_rad', 'instrument_rad', 'sample_rad', 'standard_rad', 'corrected_rad']
REASONS = ['nonpositive_width', 'nonpositive_observation', 'degenerate_angles',
           'nonpositive_intercept', 'negative_strain']


def load_config(path):
    cfg = json.loads(path.read_text())
    required = {'wavelength_nm', 'shape_factor', 'size_nm', 'strain_ue', 'bias_mrad',
                'sample_noise_mrad', 'standard_noise_mrad', 'spans_deg', 'narrow_deg',
                'wide_deg', 'trials', 'seed'}
    if not isinstance(cfg, dict) or cfg.keys() != required:
        raise ValueError('configuration requires exactly the fields in settings.json')
    for key, value in cfg.items():
        values = value if key in ('strain_ue', 'bias_mrad', 'spans_deg') else [value]
        if (not isinstance(values, list) or not values or
                any(type(v) not in (int, float) or not isfinite(v) for v in values) or
                len(values) != len(set(values))):
            raise ValueError(f'{key} requires finite numeric values without duplicates')
    if any(cfg[k] <= 0 for k in ('wavelength_nm', 'shape_factor', 'size_nm')):
        raise ValueError('wavelength_nm, shape_factor and size_nm must be positive')
    if min(cfg['sample_noise_mrad'], cfg['standard_noise_mrad'], *cfg['strain_ue']) < 0:
        raise ValueError('noise scales and the true microstrain must be nonnegative')
    if type(cfg['trials']) != int or cfg['trials'] < 1 or type(cfg['seed']) != int:
        raise ValueError('trials must be a positive integer and seed must be an integer')
    if (not all(0 < span < 140 for span in cfg['spans_deg']) or
            cfg['narrow_deg'] not in cfg['spans_deg'] or cfg['wide_deg'] not in cfg['spans_deg'] or
            cfg['narrow_deg'] >= cfg['wide_deg']):
        raise ValueError('choose two ordered comparison spans from spans_deg, all between 0 and 140')
    return cfg


def quantile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    lo = floor(index)
    return ordered[lo] + (index - lo) * (ordered[min(lo + 1, len(ordered)-1)] - ordered[lo])


def write_rows(path, columns, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        out = csv.writer(stream)
        out.writerow(columns)
        out.writerows(rows)


def conditioning_resolution(cfg, baseline, strain):
    """First-order fit sensitivity to roundoff in the transformed six-peak observations."""
    x = [sin(radians(row['two_theta_deg'] / 2)) for row in baseline]
    mean = sum(x) / len(x)
    spread = sum((value - mean)**2 for value in x)
    if not spread:
        return inf, inf
    # Include subtraction of the instrumental width and the angular transform.
    magnitude = max(max(row['sample_rad'], row['standard_rad']) for row in baseline)
    dy = 32 * (ulp(magnitude) + abs(4e-6 * strain) * max(ulp(value) for value in x))
    slope_error = dy * sum(abs(value - mean) for value in x) / spread
    intercept_error = dy + abs(mean) * slope_error
    intercept = cfg['shape_factor'] * cfg['wavelength_nm'] / cfg['size_nm']
    size_error = (cfg['size_nm'] * intercept_error / (intercept - intercept_error)
                  if intercept_error < intercept else inf)
    return size_error, slope_error * 250000


def assess(narrow, wide, *, exact_corrected_model=False, resolution=(0, 0)):
    targets = ['d_med_nm', 'e_med_ue']
    if any(row[key] is None for row in (narrow, wide) for key in targets):
        return 'no_valid_pair'
    # A positive reduction requires a strictly positive reference error.
    floors = {'d_med_nm': 1e-9, 'e_med_ue': 1e-6}
    if all(max(narrow[k], wide[k]) <= floors[k] for k in targets):
        return 'at_numerical_floor'
    # With exact synthetic observations any residual is numerical, even for an ill-conditioned fit.
    if exact_corrected_model:
        return 'numerical_conditioning_only'
    if any(narrow[k] - wide[k] <= guard for k, guard in zip(targets, resolution) if guard > 0):
        if all(wide[k] <= 0.8 * narrow[k] for k in targets):
            return 'numerical_conditioning_only'
    if (all(narrow[k] > floors[k] and wide[k] <= 0.8 * narrow[k] for k in targets) and
            wide['invalid_fraction'] <= narrow['invalid_fraction'] + 0.02 + 1e-15):
        return 'supported'
    return 'not_supported'


def run(cfg, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / 'config.json').write_text(json.dumps(cfg, indent=2) + '\n')
    noise_bank = [disturbances(cfg['seed'], trial) for trial in range(cfg['trials'])]
    write_rows(outdir / 'draws.csv', ['trial', 'peak_index', 'sample_z', 'standard_z'],
               ([i, j, *pair] for i, noise in enumerate(noise_bank) for j, pair in enumerate(noise)))
    summary = {}
    resolution = {}
    disturbed = {}
    failure_peaks = []
    first_seen = set()
    with (outdir / 'trials.csv.gz').open('wb') as disk:
        with gzip.GzipFile(filename='', mode='wb', fileobj=disk, mtime=0, compresslevel=6) as comp:
            with io.TextIOWrapper(comp, newline='', encoding='utf-8') as stream:
                writer = csv.writer(stream)
                writer.writerow(CONDITION + ['trial'] + FIT + ['size_abs_nm', 'strain_abs_ue'])
                for strain in cfg['strain_ue']:
                    for bias in cfg['bias_mrad']:
                        for span in cfg['spans_deg']:
                            angles = angles_for_span(span)
                            baseline = peaks(cfg, angles, strain, 0, [(0, 0)] * len(angles))
                            resolution[strain, span] = conditioning_resolution(cfg, baseline, strain)
                            changed = False
                            stats = {}
                            for trial, noise in enumerate(noise_bank):
                                rows = peaks(cfg, angles, strain, bias, noise)
                                if not changed:
                                    changed = any(r['corrected_rad'] != b['corrected_rad']
                                                  for r, b in zip(rows, baseline))
                                for method, fit in compare(rows, cfg).items():
                                    key = (strain, bias, span, method)
                                    ds, es, count = stats.setdefault(method, ([], [], Counter()))
                                    count[fit.reason] += 1
                                    de = None if fit.size_nm is None else abs(fit.size_nm - cfg['size_nm'])
                                    ee = None if fit.strain_ue is None else abs(fit.strain_ue - strain)
                                    writer.writerow([*key, trial, fit.reason, fit.intercept_rad, fit.slope_rad,
                                                     fit.size_nm, fit.strain_ue, de, ee])
                                    if fit.reason == 'ok':
                                        ds.append(de)
                                        es.append(ee)
                                    elif (*key, fit.reason) not in first_seen:
                                        first_seen.add((*key, fit.reason))
                                        for j, row in enumerate(rows):
                                            failure_peaks.append([*key, trial, fit.reason, j, *row.values()])
                            disturbed[strain, bias, span] = changed
                            for method, (ds, es, count) in stats.items():
                                n = len(noise_bank)
                                summary[strain, bias, span, method] = dict(
                                    total=n, valid=len(ds), invalid_fraction=(n-len(ds))/n,
                                    d_med_nm=quantile(ds, 0.5), d_p90_nm=quantile(ds, 0.9),
                                    e_med_ue=quantile(es, 0.5), e_p90_ue=quantile(es, 0.9),
                                    **{reason: count[reason] for reason in REASONS})
    metrics = list(next(iter(summary.values())))
    write_rows(outdir / 'summary.csv', CONDITION + metrics,
               ([*key, *values.values()] for key, values in summary.items()))
    write_rows(outdir / 'first_failure_peaks.csv', CONDITION + ['trial', 'reason', 'peak_index'] + PEAK,
               failure_peaks)
    decisions = []
    for strain in cfg['strain_ue']:
        for bias in cfg['bias_mrad']:
            pair = [summary[strain, bias, span, 'corrected'] for span in (cfg['narrow_deg'], cfg['wide_deg'])]
            metrics = ['valid', 'invalid_fraction', 'd_med_nm', 'e_med_ue']
            spans = (cfg['narrow_deg'], cfg['wide_deg'])
            exact = not any(disturbed[strain, bias, span] for span in spans)
            guard = tuple(sum(values) for values in zip(*(resolution[strain, span] for span in spans)))
            decisions.append([strain, bias, assess(*pair, exact_corrected_model=exact, resolution=guard), *[r[k] for r in pair for k in metrics]])
    columns = ['strain_ue', 'bias_mrad', 'decision'] + [p + k for p in ('narrow_', 'wide_') for k in metrics]
    write_rows(outdir / 'decisions.csv', columns, decisions)
    return decisions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=HERE/'settings.json')
    commands = parser.add_subparsers(dest='cmd', required=True)
    study = commands.add_parser('study', help='export paired estimates and condition summaries')
    study.add_argument('--out', required=True, type=Path)
    replay = commands.add_parser('replay', help='show six peaks and three estimates for one trial')
    replay.add_argument('--trial', type=int, default=0)
    replay.add_argument('--span', type=float, default=100)
    replay.add_argument('--strain', type=float, default=400)
    replay.add_argument('--bias', type=float, default=0)
    args = parser.parse_args()
    try:
        cfg = load_config(args.config)
        if args.cmd == 'study':
            decisions = run(cfg, args.out)
            for strain, bias, decision, *_ in decisions:
                print(f'{strain:g} µε, standard {bias:+g} mrad    {decision}')
            print(f'Wrote {args.out}/summary.csv and {args.out}/trials.csv.gz')
        else:
            if (args.trial < 0 or not 0 < args.span < 140 or not isfinite(args.strain) or
                    args.strain < 0 or not isfinite(args.bias)):
                raise ValueError('require trial >= 0, 0 < span < 140, finite bias and finite strain >= 0')
            rows = peaks(cfg, angles_for_span(args.span), args.strain, args.bias,
                         disturbances(cfg['seed'], args.trial))
            result = {method: asdict(fit) for method, fit in compare(rows, cfg).items()}
            print(json.dumps({'trial': args.trial, 'true_size_nm': cfg['size_nm'],
                              'true_strain_ue': args.strain, 'standard_bias_mrad': args.bias,
                              'peaks': rows, 'fits': result}, indent=2, allow_nan=False))
    except (ValueError, OSError) as err:
        parser.exit(2, f'error: {err}\n')


if __name__ == '__main__':
    main()

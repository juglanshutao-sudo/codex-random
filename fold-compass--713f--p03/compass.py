"""Portable fold experiment and CSV entry points. See README.md for conventions."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from fold import CASES, GRID, LOSS, angles, bootstrap, diagnose, endpoint_comparison, profile, read_sites, simulate

SEED = 713003
DRAWS = 399


def write_rows(path, rows, fields=None):
    rows = iter(rows)
    first = next(rows)
    with open(path, 'w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or first.keys())
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')


def band_string(bands):
    return '|'.join(f'{a}:{b}' for a, b in bands)


def site_rows(sites):
    ds, incs = angles(sites.obs)
    for name, d, i, strike, dip in zip(sites.ids, ds, incs, sites.strike, sites.dip):
        yield dict(site=name, dec_deg=float(d)%360, inc_deg=i,
                   strike_deg=strike, dip_deg=dip)


def analyze(sites, out, draws, seed):
    out.mkdir(parents=True, exist_ok=True)
    tau, resultant, tensors = profile(sites)
    info = diagnose(tau)
    write_rows(out/'curve.csv', (dict(unfold_pct=q, tau1=t, resultant=r)
                                for q, t, r in zip(GRID, tau, resultant)))
    boots = []
    valid = []
    for draw, (indices, result) in enumerate(bootstrap(tensors, draws, seed)):
        boots.append(dict(draw=draw, status=result['status'], peak_pct=result['peak'],
                          near_peak=band_string(result['bands']),
                          row_indices=' '.join(str(j) for j in indices)))
        if result['peak'] is not None:
            valid.append(result['peak'])
    write_rows(out/'bootstrap.csv', boots)
    info.update(n_sites=len(sites.ids), draws=draws, seed=seed,
                resolved_draws=len(valid), profile_loss=LOSS,
                percentile95=list(map(float, np.percentile(valid, [2.5, 97.5])))
                if len(valid) == draws and info['status']=='resolved' else None)
    write_json(out/'summary.json', info)
    return info


def experiment(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, summaries = [], {}
    for case, truth in CASES.items():
        case_out = out/case
        sample = simulate(case, SEED)
        case_out.mkdir(exist_ok=True)
        write_rows(case_out/'sites.csv', site_rows(sample))
        example = analyze(sample, case_out, DRAWS, SEED+100000)
        errors, hits = [], 0
        endpoint_counts = {'0': 0, '100': 0, 'tie': 0}
        for trial in range(100):
            sites = simulate(case, SEED+trial)
            tau, resultant, _ = profile(sites)
            diag = diagnose(tau)
            peak = diag['peak']
            error = None if peak is None else peak-truth
            if error is not None:
                errors.append(error)
                hits += abs(error) <= 10
            endpoint, delta = endpoint_comparison(tau)
            endpoint_counts[str(endpoint) if endpoint is not None else 'tie'] += 1
            rows.append(dict(case=case, trial=trial, seed=SEED+trial, truth_pct=truth,
                             status=diag['status'], peak_pct=peak, error_pp=error,
                             near_peak=band_string(diag['bands']), curve_span=diag['amplitude'],
                             endpoint_pct=endpoint, endpoint_delta_tau=delta,
                             endpoint_tie=endpoint is None, resultant_at_truth=resultant[truth+20]))
        summaries[case] = dict(trials=100, hits_within_10pp=hits, resolved=len(errors),
                               endpoints=endpoint_counts,
                               mean_absolute_error_pp=float(np.mean(np.abs(errors))) if errors else None,
                               error_range_pp=[min(errors), max(errors)] if errors else None,
                               example=example)
    write_rows(out/'trials.csv', rows)
    write_json(out/'results.json', summaries)
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    run = subs.add_parser('experiment', help='run all six fixed conditions')
    run.add_argument('--out', type=Path, required=True)
    scan = subs.add_parser('scan', help='analyze a station table')
    scan.add_argument('sites', type=Path)
    scan.add_argument('--out', type=Path, required=True)
    scan.add_argument('--draws', type=int, default=DRAWS)
    scan.add_argument('--seed', type=int, default=SEED+100000)
    args = parser.parse_args()
    try:
        if args.command == 'experiment':
            result = experiment(args.out)
            print(json.dumps({k: [v['hits_within_10pp'], v['trials']] for k, v in result.items()}))
        else:
            if args.draws < 1 or args.seed < 0:
                parser.error('draws must be positive and seed nonnegative')
            print(json.dumps(analyze(read_sites(args.sites), args.out, args.draws, args.seed), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()

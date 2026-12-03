"""Reproduce the frozen sweep or run a single scenario; all outputs are local."""
import argparse
import csv
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path
import numpy as np
from optics import Settings, analyze, clean_frames, observe

SEEDS = (17, 41, 73, 101, 149)
STEPS = (78., 90., 102.)
SPANS = (0., .12, 4.8)
HARMONICS = (0., .04, .14)
NOISES = (0., .01, .04)


def write_csv(path, records):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def case(out, settings):
    frames, truth, amplitude = observe(settings)
    stats, errors, mask, grid, curve = analyze(frames, truth, settings.step)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out/'frames.npz', frames=frames, truth_rad=truth, amplitude=amplitude)
    np.savez_compressed(out/'maps.npz', mask=mask, **errors)
    write_csv(out/'profile.csv', [{'step_deg': d, 'projected_mse': e} for d, e in zip(grid, curve)])
    write_json(out/'result.json', {**asdict(settings), **stats})
    return stats


def sweep(out):
    out.mkdir(parents=True, exist_ok=True)
    # Lossless factored raw exposures. For every row, recorded frames = clean + sigma * white.
    white = np.stack([np.random.default_rng(s).standard_normal((4, 16, 24)) for s in SEEDS])
    order = list(product(STEPS, SPANS, HARMONICS))
    clean_bank, phase_bank, results = [], [], []
    for base_id, (step, span, harmonic) in enumerate(order):
        settings = Settings(step=step, span=span, harmonic=harmonic)
        clean, truth, _ = clean_frames(settings)
        clean_bank.append(clean)
        phase_bank.append(truth)
        for noise, (noise_id, seed) in product(NOISES, enumerate(SEEDS)):
            stats = analyze(clean + white[noise_id]*noise, truth, step)[0]
            results.append(dict(base_id=base_id, noise_id=noise_id, step=step, span=span,
                                harmonic=harmonic, noise=noise, seed=seed, **stats))
    write_csv(out/'sweep.csv', results)
    np.savez_compressed(out/'raw_sweep.npz', clean=clean_bank, truth_rad=phase_bank, white=white,
                        base_settings=order, seeds=SEEDS)
    cases = {'detuned': Settings(), 'flat': Settings(step=90, span=0, noise=0),
             'harmonic': Settings(step=102, harmonic=.14, span=.12, noise=0)}
    for name, settings in cases.items():
        case(out/name, settings)
    h1 = [r for r in results if r['step'] != 90 and r['span']==4.8 and r['harmonic']==0 and r['noise']==.01]
    # Reduce zero-noise repeats before counting distinct configurations.
    h2 = [r for r in results if r['noise']==0 and r['seed']==SEEDS[0] and r['span']<=.12
          and r['harmonic']>0 and r['step_error_deg'] is not None
          and abs(r['step_error_deg']) >= 5 and r['profile_residual_rms'] < .01]
    summary = {'rows':len(results), 'h1_pairs':len(h1), 'h1_positive':sum(r['paired_gain_rad']>0 for r in h1),
               'h1_min_gain_rad':min(r['paired_gain_rad'] for r in h1), 'h2_witnesses':len(h2),
               'h2_cases':[{k:r[k] for k in ('step','harmonic','span','step_hat_deg','profile_residual_rms')} for r in h2]}
    write_json(out/'findings.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action', required=True)
    run = subs.add_parser('case')
    for name, default in asdict(Settings()).items():
        run.add_argument('--'+name, type=type(default), default=default)
    run.add_argument('--out', type=Path, required=True)
    batch = subs.add_parser('sweep')
    batch.add_argument('--out', type=Path, required=True)
    args = vars(parser.parse_args())
    action, out = args.pop('action'), args.pop('out')
    try:
        res = case(out, Settings(**args)) if action == 'case' else sweep(out)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'error: {exc}\n')
    print(json.dumps(res, allow_nan=False, indent=2))


if __name__ == '__main__':
    main()

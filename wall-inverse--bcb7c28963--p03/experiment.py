"""Reproduce the four registered designs, refinement check and figures."""
import argparse
import json
from pathlib import Path

import numpy as np

from thermal import (CUTOFF, DESIGNS, SIGMA, SAMPLES, Grid, fit, log_amplitude,
                     write_csv)

SEED = 7319
REPEATS = 32


def noise(sample_id, replicate):
    return np.random.default_rng(np.random.SeedSequence([SEED, sample_id, replicate])).normal(size=8)


def observations(truth, periods, perturbation):
    return log_amplitude(*truth, periods) + SIGMA*perturbation


def summarize_sample(rows, sample):
    paired = {d: [r for r in rows if r["sample"]==sample and r["design"]==d] for d in DESIGNS}
    comparisons = []
    for baseline, alternative in zip(paired["single"], paired["wide"], strict=True):
        comparisons.append(dict(sample=sample, replicate=baseline["replicate"],
                                area_ratio=alternative["area_fraction"]/baseline["area_fraction"],
                                span_ratio=alternative["heldout_span"]/baseline["heldout_span"]))
    median_ratio = np.median([r["area_ratio"] for r in comparisons])
    hits = sum(r["span_ratio"] <= .50 for r in comparisons)
    return dict(sample=sample, median_area_ratio=float(median_ratio), span_hits=int(hits),
                n=REPEATS, pass_h1=bool(median_ratio<=.30 and hits>=24)), comparisons


def run(out, plots):
    out.mkdir(parents=True, exist_ok=True)
    native, fine = Grid(161), Grid(321)
    outcomes, measurements, checks, surfaces, profiles, geometry = [], [], [], {}, [], []
    for sample_id, (sample, truth) in enumerate(SAMPLES.items()):
        for d, periods in DESIGNS.items():
            # local derivatives w.r.t. log k and log C at the data-generating value
            columns = []
            for axis in (0, 1):
                eps = 1e-5
                plus, minus = np.array(truth), np.array(truth)
                plus[axis] *= np.exp(eps)
                minus[axis] *= np.exp(-eps)
                columns.append((log_amplitude(*plus, periods)-log_amplitude(*minus, periods))/(2*eps*SIGMA))
            singular = np.linalg.svd(np.column_stack(columns), compute_uv=False)
            geometry.append(dict(sample=sample, design=d, s_max=singular[0], s_min=singular[1],
                                 rank=int(sum(singular>1e-8*singular[0]))))
        for rep in range(REPEATS):
            z = noise(sample_id, rep)
            for d, periods in DESIGNS.items():
                y = observations(truth, periods, z)
                info, delta = fit(native, periods, y, SIGMA)
                target = log_amplitude(*truth, 3)
                exact_score = np.sum(((log_amplitude(*truth,periods)-y)/SIGMA)**2)
                row = dict(sample=sample, replicate=rep, design=d, k_truth=truth[0], c_truth=truth[1],
                           true_log_3h=target, fit_log_bias=info['best_heldout_log']-target,
                           contains_3h=int(info['heldout_min_log']<=target<=info['heldout_max_log']),
                           contains_truth=int(exact_score-info['min_chi2']<=CUTOFF), **info)
                outcomes.append(row)
                for index, (h, obs) in enumerate(zip(periods, y)):
                    measurements.append(dict(sample=sample, replicate=rep, design=d, reading=index+1,
                        period_h=h, flux_w_m2=np.exp(obs), log_flux=obs, noise_z=z[index]))
                if rep == 0:
                    finer, _ = fit(fine, periods, y, SIGMA)
                    checks.append(dict(sample=sample, design=d, area161=info['area_fraction'],
                        area321=finer['area_fraction'], span161=info['heldout_span'], span321=finer['heldout_span']))
                    for axis, values, profile in (("k",native.k,delta.min(axis=1)),("c",native.c,delta.min(axis=0))):
                        profiles.extend(dict(sample=sample,design=d,axis=axis,value=x,min_delta=v)
                                        for x,v in zip(values,profile))
                    if sample == 'plaster' and d != 'repeat':
                        surfaces[d] = delta
    for filename, records in (("observations",measurements),("fits",outcomes),("grid_refinement",checks),
                              ("profiles",profiles),("sensitivity",geometry)):
        write_csv(out/(filename+".csv"), records)
    summaries, paired = [], []
    for sample in SAMPLES:
        summary, pairs = summarize_sample(outcomes, sample)
        summaries.append(summary)
        paired.extend(pairs)
    write_csv(out/"paired.csv", paired)
    write_csv(out/"summary.csv", summaries)
    # Lossless, named 161 × 161 representative grids for downstream inspection.
    np.savez_compressed(out/"surfaces.npz", k=native.k, c=native.c, **surfaces)
    if plots:
        from figures import draw
        draw(out, native, surfaces, paired)
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("results"))
    p.add_argument("--no-plots", action="store_true")
    args = p.parse_args()
    run(args.out, not args.no_plots)

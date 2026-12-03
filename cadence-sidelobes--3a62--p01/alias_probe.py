"""Measure noiseless two-frequency ambiguity on the experiment's clock and frequency grid."""
import argparse
import csv
import json
import os
from pathlib import Path
import tempfile

import numpy as np
import cadence


PHASE = 2*np.pi*(np.arange(72)+.5)/72
PAIRS = ((.1, .3), (.2, .4))
FLIPS = (0, 1, 4, 12, 24, 48)


def grid_bin(frequency):
    if not np.isfinite(frequency) or not 0 < frequency < .5:
        raise ValueError("frequencies must be inside (0, 0.5) cycles/tick")
    k = round(frequency*cadence.FFT)
    if not 0 < k < cadence.FFT // 2 or abs(k/cadence.FFT-frequency) > 1e-14:
        raise ValueError("frequencies must lie on the k/1920 detector grid")
    return k


def harmonic_space(times, frequency):
    k = grid_bin(frequency)
    angle = 2*np.pi*((k*times) % cadence.FFT)/cadence.FFT
    columns = np.column_stack([np.cos(angle), np.sin(angle)])
    columns -= columns.mean(axis=0)
    u, singular, _ = np.linalg.svd(columns, full_matrices=False)
    valid = singular > np.finfo(float).eps * len(times)*np.sqrt(len(times))
    return columns, u[:, valid]


def diagnose(times, true_frequency, alias_frequency):
    """Extrema over the source sinusoid space and individually sampled phases."""
    if grid_bin(true_frequency) == grid_bin(alias_frequency):
        raise ValueError("provide two distinct frequencies")
    source, u = harmonic_space(times, true_frequency)
    _, v = harmonic_space(times, alias_frequency)
    projections = np.linalg.svd(v.T @ u, compute_uv=False)**2
    # A higher-dimensional source has directions orthogonal to the entire target.
    ratios = np.pad(np.clip(projections, 0., 1.), (0, u.shape[1]-projections.size))
    signals = source @ np.vstack([np.cos(PHASE), -np.sin(PHASE)])
    energy = np.sum(signals**2, axis=0)
    valid = energy > len(times)*1e-24
    fitted_energy = np.sum((v.T @ signals)**2, axis=0)
    phase_r2 = np.full(len(PHASE), np.nan)
    np.divide(fitted_energy, energy, out=phase_r2, where=valid)
    phase_r2 = np.clip(phase_r2, 0.,1.)
    summary = dict(observations=len(times), true_freq=true_frequency, alias_freq=alias_frequency,
                   source_rank=u.shape[1], alias_rank=v.shape[1],
                   min_r2_all=float(ratios.min()) if ratios.size else None,
                   max_r2_all=float(ratios.max()) if ratios.size else None,
                   phases_defined=int(valid.sum()),
                   phases_r2_ge_099=int((phase_r2 >= .99-cadence.TIE_POWER_ATOL).sum()))
    return summary, phase_r2


def modified_schedule(count):
    gaps = np.tile([2,3], (48,1))
    pairs = ((np.arange(count)+.5)*48/count).astype(int) if count else np.array([],dtype=int)
    gaps[pairs] = [3,2]
    return cadence.read_times(gaps.ravel().tolist()), 2*pairs+1


def write_table(path, rows):
    with path.open("w", newline="") as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]))
        table.writeheader()
        table.writerows(rows)


def study(out):
    summaries, phases = [], []
    for count in FLIPS:
        times, changed = modified_schedule(count)
        conditions = [("complete",times)]
        if count == 1:
            conditions.append(("omit_edited_exposure",np.delete(times,changed)))
        for condition, t in conditions:
            for pair in PAIRS:
                for source, alias in (pair, pair[::-1]):
                    values, r2 = diagnose(t,source,alias)
                    identifier = dict(flipped_pairs=count, condition=condition)
                    summaries.append({**identifier, **values})
                    phases.extend({**identifier, "true_freq":source, "alias_freq":alias,
                                   "phase_index":j, "phase_rad":PHASE[j],
                                   "alias_r2":x if np.isfinite(x) else ""}
                                  for j,x in enumerate(r2))
    write_table(out/"summary.csv", summaries)
    write_table(out/"phases.csv", phases)
    return len(summaries), len(phases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    run = commands.add_parser("study", help="reproduce the fixed phase-sensitivity experiment")
    run.add_argument("--out", required=True, type=Path, help="new directory")
    one = commands.add_parser("inspect", help="measure directional ambiguity on a custom legal schedule")
    one.add_argument("gaps",type=Path,help="JSON array of 96 gaps")
    one.add_argument("true_freq",type=float)
    one.add_argument("alias_freq",type=float)
    one.add_argument("--drop",type=int,nargs="+",default=[],metavar="INDEX",
                     help="zero-based exposure indices to omit")
    args = parser.parse_args()
    try:
        if args.action == "inspect":
            times = cadence.read_times(json.loads(args.gaps.read_text()))
            if any(i < 0 or i >= len(times) for i in args.drop) or len(set(args.drop)) != len(args.drop):
                raise ValueError("drop indices must be unique integers in [0, 96]")
            times = np.delete(times, args.drop) if args.drop else times
            if len(times) < 4:
                raise ValueError("at least four observations must remain")
            summary, _ = diagnose(times, args.true_freq, args.alias_freq)
            print(json.dumps(summary, indent=2, allow_nan=False))
        else:
            if args.out.exists() or args.out.is_symlink():
                raise ValueError(f"choose a new output path; already exists: {args.out}")
            with tempfile.TemporaryDirectory(dir=args.out.parent) as temporary:
                output = Path(temporary)/"results"
                output.mkdir()
                cases, phases = study(output)
                os.rename(output, args.out)
            print(f"{cases} directed cases, {phases} phase records in {args.out}")
    except (ValueError,OSError) as exc:
        parser.exit(2, f"alias_probe: {exc}\n")


if __name__ == "__main__":
    main()

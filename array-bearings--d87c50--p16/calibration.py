"""Recover relative 2-D microphone coordinates from known far-field pilot takes."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from bearings import prepare, summarize
from model import scan, synthesize


def recover(pilots, headings, freq, fs, speed, reference_bound):
    """Estimate microphone coordinates using pilot samples, never test labels."""
    if not 0 < reference_bound < speed / (2 * freq):
        raise ValueError("reference distance bound must be less than half a pilot wavelength")
    angles = np.deg2rad(headings)
    directions = np.column_stack((np.cos(angles), np.sin(angles)))
    if len(angles) < 2 or np.linalg.cond(directions) > 20:
        raise ValueError("pilot directions must independently resolve x and y (condition <= 20)")
    length = pilots.shape[-1]
    k = freq * length / fs
    if not 0 < freq < fs / 2 or abs(k - round(k)) > 1e-9:
        raise ValueError("pilot must be bin-centered and below Nyquist")
    coeff = np.fft.rfft(pilots, axis=-1)[:, :, round(k)]
    relative_phase = np.angle(coeff * coeff[:, :1].conj())
    projected_m = relative_phase * speed / (2 * np.pi * freq)
    return np.linalg.lstsq(directions, projected_m, rcond=None)[0].T


def bearing_error(pressure, pos, grid, speed, fs, angle):
    curve = scan(pressure, pos, grid, speed, fs)
    result = summarize(grid, curve, angle)
    return result["estimate_deg"], result["estimate_error_deg"]


def export_rows(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(sheet, out):
    spec = json.loads(sheet.read_text())
    source = json.loads((sheet.parent / spec["classroom_sheet"]).read_text())
    speed, grid, scenes = prepare(source)
    template = next((row for row in scenes if row[0] == spec["template_scene"]), None)
    if template is None:
        raise ValueError("unknown template scene")
    _, nominal, _, fs, n, components = template
    offsets = np.asarray(spec["offsets_m"], dtype=float)
    if offsets.shape != nominal.shape or not np.isfinite(offsets).all():
        raise ValueError("one finite (x,y) offset required for each microphone")
    true = nominal + offsets
    bound = spec["reference_distance_bound_m"]
    if np.linalg.norm(true - true[0], axis=1).max() > bound:
        raise ValueError("synthetic layout exceeds declared reference distance bound")
    headings, hz = spec["pilot_angles_deg"], spec["pilot_hz"]
    targets = spec["target_angles_deg"]
    if not len(targets) or not np.isfinite(targets).all() or not np.isfinite(headings).all():
        raise ValueError("provide finite pilot and test headings")
    snrs = spec["pilot_snr_db"]
    if not snrs or any(s is not None and not np.isfinite(s) for s in snrs):
        raise ValueError("provide finite SNR values or null for clean pilots")
    repeats = spec["repeats"]
    if type(repeats) is not int or not 1 <= repeats <= 200:
        raise ValueError("repeats must be an integer from 1 to 200")
    clean = np.stack([synthesize(true, a, speed, fs, n, [(hz, 1., .23)]) for a in headings])
    clean_layout = recover(clean, headings, hz, fs, speed, bound)
    pressures = [synthesize(true, a, speed, fs, n, components) for a in targets]
    nominal_results = [bearing_error(p, nominal, grid, speed, fs, a) for a, p in zip(targets, pressures)]
    known_results = [bearing_error(p, true, grid, speed, fs, a) for a, p in zip(targets, pressures)]
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "heldout-pressure.npy", pressures, allow_pickle=False)
    estimates, layouts, summaries = [], [], []
    for snr in snrs:
        group = "clean" if snr is None else f"{snr:g}dB"
        pos_errors, angle_errors = [], []
        for index in range(1 if snr is None else repeats):
            seed = spec["first_seed"] + index
            rng = np.random.default_rng(seed)
            pilot = clean if snr is None else clean + rng.normal(
                0., np.sqrt(.5 * 10**(-snr / 10)), size=clean.shape)
            fitted = recover(pilot, headings, hz, fs, speed, bound)
            if index == 0:
                np.save(out / f"pilots-{group}.npy", pilot, allow_pickle=False)
            relative = true - true[0]
            rmse_mm = float(1000 * np.sqrt(np.mean(np.sum((fitted - relative)**2, axis=1))))
            pos_errors.append(rmse_mm)
            for mic, coord in enumerate(fitted):
                layouts.append(dict(snr=group, seed=seed, mic=mic, x_m=coord[0], y_m=coord[1]))
            for a, p, nom, known in zip(targets, pressures, nominal_results, known_results):
                est, err = bearing_error(p, fitted, grid, speed, fs, a)
                estimates.append(dict(snr=group, seed=seed, truth_deg=a, nominal_deg=nom[0],
                                      fit_deg=est, known_deg=known[0], nominal_error_deg=nom[1],
                                      fit_error_deg=err, known_error_deg=known[1]))
                angle_errors.append(err)
        summaries.append(dict(pilot=group, calibration_trials=len(pos_errors),
                              heldout_cases=len(angle_errors), mean_layout_rmse_mm=np.mean(pos_errors),
                              mean_fit_error_deg=np.mean(angle_errors), p90_fit_error_deg=np.percentile(angle_errors,90),
                              mean_nominal_error_deg=np.mean([p[1] for p in nominal_results]),
                              mean_known_error_deg=np.mean([p[1] for p in known_results])))
    export_rows(out / "bearings.csv", estimates)
    export_rows(out / "layouts.csv", layouts)
    export_rows(out / "summary.csv", summaries)
    draw(out / "calibration.png", nominal-nominal[0], true-true[0], clean_layout, summaries)
    for s in summaries:
        print(f"{s['pilot']:8}  layout RMS {s['mean_layout_rmse_mm']:7.3f} mm  "
              f"bearing MAE {s['mean_fit_error_deg']:6.2f}°  nominal {s['mean_nominal_error_deg']:.2f}°")


def draw(path, nominal, actual, recovered, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,(ax,bx) = plt.subplots(1,2,figsize=(8,3.4), constrained_layout=True)
    ax.scatter(*(nominal*1000).T, color="#88858c", marker="x", label="Nominal")
    ax.scatter(*(actual*1000).T, s=80, facecolors="none", edgecolors="#c05838", label="True")
    ax.scatter(*(recovered*1000).T, s=12, color="#126966", label="Clean-pilot fit")
    ax.set(xlabel="x (mm)", ylabel="y (mm)", title="Microphone positions", aspect="equal")
    ax.legend(fontsize=8)
    bx.bar([s['pilot'] for s in summary], [s['mean_fit_error_deg'] for s in summary], color="#126966")
    bx.axhline(summary[0]['mean_nominal_error_deg'],color="#c05838", ls="--", label="Nominal map")
    bx.set(xlabel="Pilot recording SNR", ylabel="Mean absolute bearing error (°)", title="Held-out source angles")
    bx.legend(fontsize=8)
    fig.savefig(path,dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.sheet, args.out)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, f"Calibration error: {exc}\n")

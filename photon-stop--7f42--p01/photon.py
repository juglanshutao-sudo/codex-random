"""Select an RL stopping point for simulated or measured integer photon counts."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from model import STEPS, Operator, relative_error, richardson_lucy, split_counts, validation_curve
from scenes import FAMILIES, make_trial


def plot_case(path, panels, nll, errors, decision, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(10, 6.8), layout="constrained")
    grid = fig.add_gridspec(2, 4, height_ratios=(1., 1.15))
    # Identical scale in all image panels. Count images in the real-input view
    # are exposure-corrected estimates of the same underlying intensity.
    ceiling = max(np.percentile(v, 99.3) for _, v in panels)
    for i, (label, im) in enumerate(panels):
        ax = fig.add_subplot(grid[0, i])
        ax.imshow(im, cmap="magma", vmin=0, vmax=max(ceiling, 1e-12), interpolation="nearest")
        ax.set_title(label, fontsize=11)
        ax.axis("off")
    ax = fig.add_subplot(grid[1, :2] if errors is not None else grid[1, :])
    finite = np.isfinite(nll)
    if finite.any():
        ax.plot(np.asarray(STEPS)[finite], nll[finite]-nll[finite].min(), "o-", color="#006b67", ms=4)
    else:
        ax.text(.5, .5, "No finite validation likelihood", ha="center", transform=ax.transAxes)
    ax.axvline(decision, color="#a34725", linestyle="--", label=f"Selected {decision}")
    ax.set_ylabel("Held-out NLL above minimum / pixel")
    ax.legend(frameon=False)
    axes = [ax]
    if errors is not None:
        bx = fig.add_subplot(grid[1, 2:])
        bx.plot(STEPS, errors, "o-", color="#49497c", ms=4)
        oracle = STEPS[int(np.argmin(errors))]
        bx.axvline(oracle, color="#49497c", linestyle=":", label=f"Oracle {oracle}")
        bx.axvline(decision, color="#a34725", linestyle="--", label=f"Selected {decision}")
        bx.set_ylabel("Object-space normalized MSE")
        bx.legend(frameon=False)
        axes.append(bx)
    for axis in axes:
        axis.set_xscale("log", base=2)
        axis.set_xticks([1, 2, 4, 8, 16, 32, 64], labels=[1, 2, 4, 8, 16, 32, 64])
        axis.set_xlabel("Richardson–Lucy iterations")
        axis.grid(axis="y", alpha=.2)
        axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle(title, ha="left", x=.015, fontsize=17, fontweight="bold")
    fig.savefig(path, dpi=135)
    plt.close(fig)


def run_case(data, op, exposure, out, title):
    counts, fit, valid, truth = data
    loss = validation_curve(fit, valid, op)
    idx = int(np.argmin(loss)) if valid.any() and fit.any() and np.isfinite(loss).any() else 0
    selected = STEPS[idx]
    estimates = {k: x/exposure for k, x, _ in richardson_lucy(counts, op)}
    reconstruction = estimates[selected]
    errors = None
    out.mkdir(parents=True, exist_ok=True)
    flags = []
    if not valid.any():
        flags.append("no validation photons; smallest tied step used")
    if not fit.any():
        flags.append("no training photons; candidate ranking uninformative")
    if not np.isfinite(loss).any():
        flags.append("all candidate losses infinite; step 1 fallback")
    fit_total = sum(map(int, fit.flat))
    valid_total = sum(map(int, valid.flat))
    info = dict(title=title, selected=selected, total_counts=fit_total + valid_total,
                fit_counts=fit_total, validation_counts=valid_total, exposure=exposure,
                ranking_flags=flags)
    payload = dict(counts=counts, train=fit, validation=valid,
                   reconstruction=reconstruction, assumed_transfer=op.transfer)
    if truth is not None:
        errors = [float(relative_error(estimates[k], truth)) for k in STEPS]
        oracle = STEPS[int(np.argmin(errors))]
        info.update(oracle=oracle, selected_nmse=errors[idx], oracle_nmse=min(errors))
        payload.update(truth=truth, oracle=estimates[oracle])
        panels = (("Object truth", truth), ("Observed counts / exposure", counts/exposure),
                  (f"Selected · {selected} iterations", reconstruction), (f"Oracle · {oracle} iterations", estimates[oracle]))
    else:
        panels = (("Observed / exposure", counts/exposure), ("Training / fit exposure", fit/(.8*exposure)),
                  ("Held out / test exposure", valid/(.2*exposure)), (f"Selected · {selected} iterations", reconstruction))
    np.savez_compressed(out/"images.npz", **payload)
    with (out/"curve.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["iteration", "heldout_nll_per_pixel", "object_nmse"])
        for i, k in enumerate(STEPS):
            w.writerow([k, loss[i], errors[i] if errors is not None else ""])
    (out/"selection.json").write_text(json.dumps(info, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    plot_case(out/"reconstruction.png", panels, loss, errors, selected, title)
    print(json.dumps(info, ensure_ascii=False))


def positive(s):
    value = float(s)
    if not np.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("expected a positive finite number")
    return value


def natural(s):
    value = int(s)
    if value < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="simulate a known object and measure oracle error")
    demo.add_argument("--family", choices=FAMILIES, default="line")
    demo.add_argument("--photons", type=positive, default=2., help="mean photons/pixel")
    demo.add_argument("--true-sigma", type=positive, default=1.5)
    demo.add_argument("--factor", type=positive, default=1.2, help="assumed sigma / true sigma")
    demo.add_argument("--seed", type=natural, default=0)
    demo.add_argument("--partition", choices=("demo","development","holdout","probe"), default="demo")
    restore = commands.add_parser("restore", help="load a 2D NumPy count map and export the full-data fit")
    restore.add_argument("counts", type=Path)
    blur = restore.add_mutually_exclusive_group(required=True)
    blur.add_argument("--sigma", type=positive, help="Gaussian PSF width in pixels")
    blur.add_argument("--psf", type=Path, help="odd centered PSF array in .npy")
    restore.add_argument("--exposure", type=positive, default=1.)
    restore.add_argument("--seed", type=natural, default=0)
    for sub in (demo, restore):
        sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            truth, counts, fit, valid, _, _ = make_trial(args.partition, args.family, args.photons, args.seed,
                                                        sigma=args.true_sigma)
            op = Operator.gaussian(truth.shape, args.true_sigma * args.factor)
            title = f"Photon Stop  /  {args.family}  /  {args.photons:g} photons per pixel  /  {args.factor:g}× PSF"
            run_case((counts, fit, valid, truth), op, args.photons, args.out, title)
        else:
            counts = np.load(args.counts, allow_pickle=False)
            if not isinstance(counts, np.ndarray) or counts.ndim != 2 or min(counts.shape) == 0:
                raise ValueError("input must be a nonempty two-dimensional .npy array")
            fit, valid = split_counts(counts, np.random.default_rng(args.seed))
            op = (Operator(counts.shape, np.load(args.psf, allow_pickle=False)) if args.psf
                  else Operator.gaussian(counts.shape, args.sigma))
            run_case((counts, fit, valid, None), op, args.exposure, args.out, f"Photon Stop  /  {args.counts.name}")
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

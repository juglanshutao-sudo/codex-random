"""Run preregistered study, or generate a single inspectable two-hypothesis case."""
import argparse
import csv
import itertools
import json
import math
import platform
import wave
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from quietbridge import (FAMILIES, METHODS, WINDOWS, Transform, decide, distance_model,
                         generator, metrics, packets, reconstructions, simulate_oracle)

CHECKPOINTS = (8, 32, 128)
LEVELS = (0., .001, .01, .1)
NOISE = (0., .03)
HEADER = dict(fontsize=11, loc="left", fontweight="bold")


def csvout(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def savefig(fig, path):
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def saveaudio(path, signal, scale):
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        f.writeframes(np.round(signal/scale*30000).astype("<i2").tobytes())


def setup(seed, family, gap, bridge, sigma, shape, tr, sign, flip="half"):
    pkt = packets(family, gap, bridge, seed, shape, flip)
    a = abs(tr.analysis(pkt.plus))
    b = abs(tr.analysis(pkt.minus))
    actual = a if sign > 0 else b
    y = actual + sigma * generator(seed, 100).normal(size=actual.shape)
    d, tie, expected = distance_model(a, b, sigma)
    outcome = decide(y, a, b, generator(seed, 101), tie)
    return pkt, a, b, actual, y, d, tie, expected, outcome


def evaluate(tr, pkt, actual, observation, sign, method, seed, checkpoints):
    clipped = np.maximum(observation, 0)
    truth = pkt.plus if sign > 0 else pkt.minus
    for step, wave, fit, init_ms in reconstructions(clipped, tr, method, seed, checkpoints):
        # Report one-sided unweighted Euclidean residuals like the measurement model.
        row = metrics(wave, truth, pkt.masks)
        row.update(iteration=step, residual=float(np.linalg.norm(abs(fit)-clipped)/np.linalg.norm(clipped)),
                   clean_residual=float(np.linalg.norm(abs(fit)-actual)/np.linalg.norm(actual)),
                   init_ms=init_ms)
        yield row, wave


def case(args):
    tr = Transform(args.size, args.hop, args.window)
    sign = args.sign
    pkt, a, b, actual, y, d, tie, expected, decision = setup(
        args.seed, args.family, args.gap, args.bridge, args.sigma, args.shape, tr, sign, args.flip)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    signals = {"plus": pkt.plus, "minus": pkt.minus}
    for method in METHODS:
        for row, wave0 in evaluate(tr, pkt, actual, y, sign, method, args.seed, CHECKPOINTS):
            rows.append(dict(method=method, **row))
        signals[method] = wave0
    np.savez_compressed(out/"samples.npz", **signals, mu_plus=a, mu_minus=b, observation=y)
    csvout(out/"checkpoints.csv", rows)
    info = {k:v for k,v in vars(args).items() if k != "out"}
    info.update(distance=d, numerical_tie=tie, probability_error=expected, oracle_sign=decision,
                negative_observation_fraction=float(np.mean(y<0)))
    (out/"model.json").write_text(json.dumps(info, indent=2)+"\n")
    scale = max(np.max(abs(x)) for x in signals.values())
    for name, x in signals.items():
        saveaudio(out/(name+".wav"), x, scale)
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(8, 5.1), layout="constrained")
    ax.plot(pkt.plus, color="#006762", linewidth=1.2, label="positive template")
    ax.plot(pkt.minus, color="#bc512d", alpha=.65, linewidth=.85, linestyle="--", label="right packet reversed" if args.flip=="packet" else "right half reversed")
    boundary = len(pkt.plus)//2 + (args.gap//2 if args.flip=="packet" else 0)
    ax.axvline(boundary, color="#555", linewidth=.6)
    ax.set(xlabel="Sample", ylabel="Amplitude")
    ax.set_title("Two packets, two relative signs", **HEADER)
    ax.legend(ncol=2, fontsize=8)
    difference = abs(a-b).T
    im=bx.imshow(difference, aspect="auto", origin="lower", interpolation="nearest",
                 extent=[-tr.hop/2, len(pkt.plus)+tr.hop/2, -.5, tr.size/2+.5],
                 cmap="magma", vmin=0, vmax=max(difference.max(), 1e-12))
    bx.set(xlabel="Frame center (samples)", ylabel="FFT bin")
    bx.set_title(f"Absolute magnitude difference   |   distance = {d:.4g}", **HEADER)
    fig.colorbar(im, ax=bx, label="Magnitude")
    savefig(fig, out/"case.png")
    print(json.dumps(info, indent=2))


def master(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = range(args.seeds)
    oracle, estimates = [], []
    grid = list(itertools.product(FAMILIES, (32, 192), LEVELS, WINDOWS, (16, 32), NOISE))
    grid = [(*g, "steady") for g in grid]
    grid += [(family, 192, b, "gaussian", 32, .03, "beating")
             for family in FAMILIES for b in LEVELS]
    for grid_id, (family, gap, bridge, window, hop, sigma, shape) in enumerate(grid):
        # Independently shuffled balanced signs for paired blind methods in each cell.
        signs = np.resize([-1, 1], args.seeds)
        generator(grid_id, 111).shuffle(signs)
        tr = Transform(128, hop, window)
        for seed in seeds:
            sign = int(signs[seed])
            pkt, a, b, actual, y, d, tie, expected, decision = setup(
                seed, family, gap, bridge, sigma, shape, tr, sign)
            stream = generator(grid_id*args.seeds+seed, 369)
            _, _, _, errors = simulate_oracle(a, b, sigma, args.draws, stream)
            facts = dict(family=family, gap=gap, bridge=bridge, window=window, hop=hop,
                         sigma=sigma, shape=shape, seed=seed)
            oracle.append(dict(**facts, distance=d, numerical_tie=int(tie), predicted=expected,
                               errors=errors, draws=args.draws))
            # Full windows/hops/gaps/levels cross for oracle. Blind controls are prespecified.
            primary = gap==192 and window=="gaussian" and hop==32
            control = bridge in (0., .01) and sigma==.03 and (
                (gap==32 and window=="gaussian" and hop==32)
                or (gap==192 and window=="hann" and hop==32)
                or (gap==192 and window=="gaussian" and hop==16))
            if primary or control:
                for method in METHODS:
                    for row, _ in evaluate(tr, pkt, actual, y, sign, method, seed, CHECKPOINTS):
                        estimates.append(dict(**facts, sign=sign, oracle_correct=int(decision==sign),
                                              method=method, **row))
    csvout(out/"oracle.csv", oracle)
    csvout(out/"reconstruction.csv", estimates)
    predicted_errors = sum(r["draws"]*r["predicted"] for r in oracle)
    variance = sum(r["draws"]*r["predicted"]*(1-r["predicted"]) for r in oracle)
    observed = sum(r["errors"] for r in oracle)
    counter = [r for r in estimates if r["correct"]==0 and r["clean_residual"]<.05]
    # Use a strictly identifiable clean case if one exists for the illustration.
    unique = [r for r in counter if r["sigma"]==0 and r["bridge"]>0]
    bright = min(unique or counter, key=lambda r:r["clean_residual"], default=None)
    summary = dict(python=platform.python_version(), numpy=np.__version__,
                   matplotlib=matplotlib.__version__, template_seeds=args.seeds, draws=args.draws,
                   oracle_rows=len(oracle), checkpoint_rows=len(estimates),
                   predicted_error_count=predicted_errors, observed_error_count=observed,
                   calibration_z=(observed-predicted_errors)/math.sqrt(variance),
                   exact_tie_cases=sum(r["numerical_tie"] for r in oracle),
                   counterexample_count=len(counter), example=bright)
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    overview(oracle, estimates, out/"findings.png")
    print(json.dumps(summary, indent=2))


def overview(oracle, estimates, path):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.8, 4), layout="constrained")
    base = lambda r: (r["gap"]==192 and r["window"]=="gaussian" and r["hop"]==32
                      and r["sigma"]==.03 and r["shape"]=="steady")
    colors = ["#096960","#b74a26","#30468a"]
    for j, family in enumerate(FAMILIES):
        sub = [r for r in oracle if base(r) and r["family"]==family]
        theoretical, observed = [], []
        for bridge in LEVELS:
            cells = [r for r in sub if r["bridge"]==bridge]
            theoretical.append(np.mean([r["predicted"] for r in cells]))
            observed.append(sum(r["errors"] for r in cells)/sum(r["draws"] for r in cells))
        x = np.arange(4)+(j-1)*.035
        ax.plot(x, theoretical, lw=1.3, color=colors[j], label=family)
        ax.scatter(x, observed, s=22, color=colors[j], zorder=3)
    for j, method in enumerate(METHODS):
        sub = [r for r in estimates if base(r) and r["method"]==method and r["iteration"]==128]
        y = [np.mean([1-r["correct"] for r in sub if r["bridge"]==b]) for b in LEVELS]
        bx.plot(np.arange(4), y, "o-", color=colors[j], label=method, lw=1.4, ms=4)
    for chart in (ax, bx):
        chart.axhline(.5, ls=":", lw=1, color="#777")
        chart.set(xticks=range(4), xticklabels=["0", ".001", ".01", ".1"], ylim=(-.04, 1.04),
                  xlabel="Bridge amplitude", ylabel="Relative-sign error rate")
        chart.grid(axis="y", alpha=.15)
        chart.legend(fontsize=8, loc="upper left")
    ax.set_title("Known templates   |   lines theory, dots observed", **HEADER)
    bx.set_title("Blind phase recovery   |   128 projections", **HEADER)
    savefig(fig, path)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("study", help="crossed oracle experiment and matched blind baselines")
    s.add_argument("--seeds", type=int, default=8)
    s.add_argument("--draws", type=int, default=128)
    s.add_argument("--out", required=True)
    c = sub.add_parser("case", help="inspect one counterfactual pair; save WAV, arrays and plots")
    c.add_argument("--seed", type=int, default=3)
    c.add_argument("--flip", choices=("half","packet"), default="half", help="reverse the right half including bridge, or only the right packet")
    c.add_argument("--gap", type=int, default=192)
    c.add_argument("--size", type=int, default=128)
    c.add_argument("--hop", type=int, default=32)
    c.add_argument("--window", choices=WINDOWS, default="gaussian")
    c.add_argument("--family", choices=FAMILIES, default="chirp")
    c.add_argument("--bridge", type=float, default=.01)
    c.add_argument("--shape", choices=("steady", "beating"), default="steady")
    c.add_argument("--sign", type=int, choices=(-1,1), default=-1)
    c.add_argument("--sigma", type=float, default=.03)
    c.add_argument("--out", required=True)
    return p


if __name__ == "__main__":
    p = parser()
    args = p.parse_args()
    try:
        if args.command=="case":
            case(args)
        else:
            if not 2 <= args.seeds <= 64 or args.seeds % 2:
                raise ValueError("--seeds must be even and between 2 and 64 for balanced signs")
            if not 2 <= args.draws <= 2048 or args.draws % 2:
                raise ValueError("--draws must be even and between 2 and 2048")
            master(args)
    except (ValueError, OSError) as e:
        p.exit(2, f"error: {e}\n")

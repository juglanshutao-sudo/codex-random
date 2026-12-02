"""Depth calibration stress and local temporal resolution, separate from H1/H2."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from physics import DEPTHS, DT, N, Inversion, observation_matrix, simulate
from experiment import KINDS, SIGMAS, write_rows

ACTUAL = .0015
ASSUMED = (.0005, .001, ACTUAL, .002, .0025, .004)


def depth_sweep(out):
    rows, summaries = [], []
    inv = {d: Inversion(observation_matrix(d)) for d in ASSUMED}
    for shape in KINDS:
        truth, (clean,) = simulate(shape, depths=(ACTUAL,))
        for sigma in SIGMAS:
            by_case = defaultdict(list)
            for seed in range(12):
                measured = clean + sigma*np.random.default_rng(seed).standard_normal(N)
                for depth, solver in inv.items():
                    for method, estimate in solver.solve(measured, sigma).items():
                        error = np.linalg.norm(estimate.flux-truth)/np.linalg.norm(truth)
                        by_case[(method, depth)].append(error)
                        rows.append(dict(shape=shape, actual_m=ACTUAL, assumed_m=depth,
                                         sigma_K=sigma, seed=seed, method=method, relative_l2=error,
                                         parameter=estimate.tuning))
            for (method, depth), errors in by_case.items():
                paired = np.asarray(errors) - np.asarray(by_case[(method, ACTUAL)])
                summaries.append(dict(shape=shape, sigma_K=sigma, actual_m=ACTUAL, assumed_m=depth,
                                      method=method, median=np.median(errors), p90=np.quantile(errors,.9),
                                      median_paired_delta=np.median(paired),
                                      improved_seeds=int(np.sum(paired < 0)), seeds=len(paired)))
    write_rows(out/"depth-trials.csv", rows)
    write_rows(out/"depth-summary.csv", summaries)


def resolution_matrix(inv, strength):
    """Estimator response to A times each unit source, at one frozen ridge strength."""
    s = inv.s[:inv.rank]
    v = inv.vt[:inv.rank]
    filters = np.zeros_like(s) if np.isinf(strength) else s*s / (s*s + strength**2)
    return (v.T * filters) @ v


def resolution(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _, clean = simulate("plateau")
    sigma = .05
    noise = sigma*np.random.default_rng(0).standard_normal(N)
    cells, summary = [], []
    fig, axes = plt.subplots(1, 3, figsize=(10.8,4.1), constrained_layout=True, sharey=True)
    for ax, depth, signal in zip(axes, DEPTHS, clean):
        inv = Inversion(observation_matrix(depth))
        strength = inv.solve(signal+noise, sigma)["ridge"].tuning
        r = resolution_matrix(inv, strength)
        for j, col in enumerate(r.T):
            # Width includes ringing and position error. Units of gain are dimensionless.
            lag_s = (np.arange(N)-j)*DT
            width = np.sqrt(np.sum((lag_s*col)**2)/np.sum(col**2))
            summary.append(dict(depth_m=depth, lambda_K_per_Wm2=strength, true_end_s=(j+1)*DT,
                                self_gain=col[j], sum_gain=col.sum(), energy_width_s=width))
            for i,gain in enumerate(col):
                cells.append(dict(depth_m=depth, true_end_s=(j+1)*DT,
                                  recovered_end_s=(i+1)*DT, gain=gain))
        im = ax.imshow(r, origin="lower", extent=(0, N*DT, 0, N*DT),
                       cmap="RdBu_r", vmin=-.5, vmax=.5, aspect="equal", interpolation="nearest")
        ax.set_title(f"Sensor {depth*1000:g} mm")
        ax.set_xlabel("True pulse time (s)")
    axes[0].set_ylabel("Recovered time (s)")
    fig.colorbar(im, ax=axes, label="Recovered / applied flux")
    fig.suptitle("Time resolution at fixed ridge strength\nPlateau calibration, noise 0.05 K, seed 0")
    fig.savefig(out/"resolution.png", dpi=140)
    plt.close(fig)
    write_rows(out/"resolution-cells.csv", cells)
    write_rows(out/"resolution-summary.csv", summary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    out=p.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    depth_sweep(out)
    resolution(out)
    print("Depth calibration and resolution outputs saved to",out)

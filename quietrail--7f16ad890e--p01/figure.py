"""Render a research figure directly from archived inputs and delivered PCM codes."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from quietrail import METHODS, N, FS, SEEDS, trace_key, spectrum


def mean_spectrum(data, case, method):
    seeds = SEEDS if METHODS[method][0] else (None,)
    powers = []
    for seed in seeds:
        codes = data[trace_key(case, method, seed)]
        hz, power = spectrum(codes.astype(float) - data[case])
        powers.append(power)
    return hz, np.mean(powers, axis=0)


def draw(archive, output):
    palette = {"tpdf": "#28589a", "ef_tpdf": "#a33f1a", "ef": "#283743"}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 4.7), layout="constrained")
    fig.suptitle("Where does the quantization error go?", fontsize=18, fontweight="bold")
    with np.load(archive, allow_pickle=False) as data:
        for method, label in [("tpdf", "TPDF"), ("ef_tpdf", "Feedback + TPDF")]:
            hz, p = mean_spectrum(data, "quiet_sine", method)
            # Average 64 interior bins in linear units, then express spectral density per Hz.
            width = 64
            usable = ((len(p)-2)//width)*width
            centers = hz[1:1+usable].reshape(-1, width).mean(axis=1)
            density = p[1:1+usable].reshape(-1, width).mean(axis=1) / (FS/N)
            left.plot(centers / 1000, 10*np.log10(density), label=label, color=palette[method])
        left.axvspan(0.02, 4, color="#4e9069", alpha=0.14)
        left.set(xlabel="Frequency (kHz)", ylabel="Error density (dB re 1 LSB²/Hz)",
                 xlim=(0, 24), title="Quiet sine  ·  0.75 LSB peak")
        hz, idle = mean_spectrum(data, "idle_dc", "ef")
        _, spread = mean_spectrum(data, "idle_dc", "ef_tpdf")
        mask = (hz >= 1400) & (hz <= 1600)
        right.plot(hz[mask], 10*np.log10(spread[mask]), label="Feedback + TPDF",
                   color=palette["ef_tpdf"], linewidth=1.3)
        k = int(1500 * N / FS)
        right.scatter([hz[k]], [10*np.log10(idle[k])], color=palette["ef"], s=44,
                      marker="D", zorder=3, label="Feedback only · 1.5 kHz line")
        right.set(xlabel="Frequency (Hz)", ylabel="Bin power (dB re 1 LSB²)",
                  title="Idle DC  ·  1/32 LSB input", xlim=(1400, 1600))
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dedede", linewidth=0.7)
        ax.legend(frameon=False, fontsize=9, loc="lower right" if ax is left else "center left")
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.archive, args.output)

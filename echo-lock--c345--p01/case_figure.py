"""Render the saved observation and both lag curves to a static scientific figure."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def render(evidence, destination):
    pair = np.genfromtxt(evidence / "case/pair.csv", names=True, delimiter=",")
    peaks = np.genfromtxt(evidence / "case/peaks.csv", names=True, delimiter=",")
    labels = json.loads((evidence / "case.json").read_text())
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.6), layout="constrained")
    time = np.arange(len(pair)) / 16
    for name, color in (("ref", "#386a80"), ("obs", "#bd5535")):
        axs[0].plot(time, pair[name], label=name, color=color, linewidth=1)
    axs[0].set(xlabel="Time (ms)", ylabel="Signal amplitude",
               title="A 10 ms observation with a stronger reflection")
    for name, color in (("raw", "#386a80"), ("phat", "#bd5535")):
        axs[1].plot(peaks["lag"], peaks[name] / np.max(np.abs(peaks[name])),
                    label=name.upper(), color=color, marker=".", linewidth=1.3)
    for key, color in (("truth", "#161616"), ("echo", "#9d5413")):
        axs[1].axvline(labels[key], color=color, linestyle="--", linewidth=1, label=key)
    axs[1].set(xlabel="Observation delay (samples)", ylabel="Score / max |score|")
    for ax in axs:
        ax.legend(loc="upper right", frameon=False, ncols=2)
        ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(destination, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence/case.png"))
    args = parser.parse_args()
    render(Path("evidence"), args.out)

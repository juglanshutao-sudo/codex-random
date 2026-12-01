"""Make the companion spectral print from the delivered PCM (optional Matplotlib)."""
import argparse
import csv
from pathlib import Path
import wave

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np


def plate(directory, dest, title):
    with wave.open(str(directory / "cue.wav")) as w:
        sr, frames = w.getframerate(), w.getnframes()
        data = np.frombuffer(w.readframes(frames), dtype="<i2").reshape(-1, 2).astype(float) / 32768
    with (directory / "timing.csv").open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    window, hop = 2048, max(128, frames // 1000)
    starts = np.arange(0, frames - window + 1, hop)
    freq = np.fft.rfftfreq(window, 1 / sr)
    amps = [np.linalg.norm(np.fft.rfft(data[i:i+window] * np.hanning(window)[:, None], axis=0), axis=1)
            for i in starts]
    spec = np.array(amps).T
    db = 20 * np.log10(np.maximum(spec / float(spec.max()), 1e-7))
    cmap = LinearSegmentedColormap.from_list("brass", ["#0e191f", "#16353c", "#2e7071", "#b19458", "#ffe5a7"])
    fig, ax = plt.subplots(figsize=(11, 4.5), dpi=125, facecolor="#101d23")
    fig.subplots_adjust(left=.09, bottom=.19, right=.98, top=.79)
    ax.set_facecolor("#0e191f")
    ax.pcolormesh((starts + window/2) / sr, freq[2:], db[2:], cmap=cmap, shading="auto", vmin=-55, vmax=0, rasterized=True)
    ax.set(yscale="log", ylim=(62, min(8000, sr / 2)), xlim=(0, frames / sr), xlabel="Time  /  seconds", ylabel="Frequency  /  Hz")
    ax.set_yticks([125, 250, 500, 1000, 2000, 4000, 8000], labels=["125", "250", "500", "1k", "2k", "4k", "8k"])
    if len(rows) <= 20:
        for i, row in enumerate(rows):
            start = float(row["start_seconds"])
            if i:
                ax.axvline(start, color="#d6e3da", alpha=.27, linewidth=.7, linestyle=(0, (2, 3)))
    fig.text(.09, .895, title, size=23, color="#fff0ce", fontfamily="DejaVu Serif")
    fig.text(.09, .824, "SHEPARD–RISSET SCORE     /     STEREO ENERGY, −55 TO 0 dB RELATIVE     /     SECTION CUTS DOTTED",
             fontsize=8, color="#a7c7c1")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors="#b4c8c4", labelsize=9)
    ax.xaxis.label.set_color("#cfdfda")
    ax.yaxis.label.set_color("#cfdfda")
    fig.savefig(dest)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--title", default="The Third Landing")
    a = p.parse_args()
    plate(a.directory, a.dest, a.title)

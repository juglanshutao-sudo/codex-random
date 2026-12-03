"""Render measured FITS pixel values into the static demonstration figure."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from primary_fits import read_image


def main():
    raw = read_image(ROOT/"examples/palomar/science-037.fits")[0]
    result = read_image(ROOT/"evidence/palomar/science-001-calibrated.fits")[0]
    figure = plt.figure(figsize=(10.2, 6.1), layout="constrained")
    grid = figure.add_gridspec(2, 3, width_ratios=[1,1,1.4], height_ratios=[0.22,1])
    heading = figure.add_subplot(grid[0,:])
    heading.axis("off")
    heading.text(0, 0.63, "VV 124   /   detector calibration", fontsize=23, weight="bold", va="center")
    heading.text(0, 0.13, "Hale 5 m  ·  LFC chip 0  ·  g band  ·  300.062 s  ·  16 January 2016",
                 fontsize=12)
    for i, (name, image) in enumerate([("Raw crop", raw), ("Calibrated crop", result)]):
        ax = figure.add_subplot(grid[1,i])
        lo, hi = np.nanpercentile(image, [2,99.8])
        shown = ax.imshow(image, origin="lower", cmap=plt.colormaps["magma"].with_extremes(bad="#3ddbbc"), vmin=lo, vmax=hi,
                          interpolation="nearest")
        ax.axhline(32, color="#3ddbbc", linestyle=":", linewidth=1.1)
        ax.plot(33, 32, marker="+", color="white", ms=9)
        ax.set(title=name, xlabel="Detector x (crop pixels)", ylabel="Detector y (crop pixels)")
        figbar = figure.colorbar(shown, ax=ax, location="bottom", shrink=0.85)
        figbar.set_label("ADU · 2–99.8 percentile display")
    ax = figure.add_subplot(grid[1,2])
    ax.set_box_aspect(1)
    ax.plot(raw[32], color="#845921", label="Raw", linewidth=1.6)
    ax.plot(result[32], color="#087e78", label="Calibrated", linewidth=1.6)
    ax.axvline(33, color="gray", linestyle=":", linewidth=1)
    for data, color in ((raw, "#845921"), (result, "#087e78")):
        ax.plot(33, data[32,33], "o", color=color, ms=4)
    ax.set(title="Cross-section at y = 32", xlabel="Detector x (crop pixels)", ylabel="ADU",
           xlim=(0,63))
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    for edge in ("right","top"):
        ax.spines[edge].set_visible(False)
    figure.savefig(ROOT/"evidence/palomar-profile.png", dpi=145)
    plt.close(figure)


if __name__ == "__main__":
    main()

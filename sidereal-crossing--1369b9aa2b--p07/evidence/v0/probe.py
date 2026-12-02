"""Geometric controls, deterministic stopwatch perturbations, CSV to stdout."""
import csv
import math
import statistics
import sys

rate = 360 * 60 / 86164.0905
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["dec_deg", "offset_radius", "attempt", "elapsed_s", "equator_only_arcmin",
              "corrected_arcmin", "mean_arcmin", "sample_sd_arcmin", "bias_percent"])
for dec in (0, 60):
    speed = rate * math.cos(math.radians(dec))
    for offset in (0, 0.6):
        chord = 30 * math.sqrt(1 - offset**2)
        durations = [chord / speed + jitter for jitter in (-0.2, 0, 0.2)]
        widths = [s * speed for s in durations]
        mean = statistics.mean(widths)
        for i, (seconds, width) in enumerate(zip(durations, widths), 1):
            out.writerow([dec, offset, i, f"{seconds:.6f}", f"{seconds*rate:.6f}",
                         f"{width:.6f}", f"{mean:.6f}", f"{statistics.stdev(widths):.6f}",
                         f"{100*(mean / 30 - 1):.6f}"])

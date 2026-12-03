"""Draw the demo's actual routing and read-back evidence to a portable PNG."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from verify import audit, rows

ROOT = Path(__file__).resolve().parent
EX, DEMO = ROOT / "examples", ROOT / "demo"
boxes = sorted(rows(EX/"boxes.csv"), key=lambda r: int(r["channel"]))
full, (target, readback, mask, decoded, _) = audit(EX/"boxes.csv", EX/"lap.csv", EX/"cue.wav", DEMO/"full")
missing, _ = audit(EX/"boxes.csv", EX/"lap.csv", EX/"cue.wav", DEMO/"without-rr", ["RR"])
rate = full["sample_rate"]
palette = ["#007f78", "#ad4716", "#624caf", "#166795", "#a33e61"]
ink, faint, red = "#1b3032", "#d8dcd5", "#b64c34"
plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": ink,
                     "xtick.color": ink, "ytick.color": ink, "axes.edgecolor": faint,
                     "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})
fig = plt.figure(figsize=(11.8, 8.8), facecolor="#fcfbf5")
fig.text(.065, .949, "A lap through five loudspeakers", size=27, weight="bold")
fig.text(.066, .908, "HORIZONTAL VBAP    /    24,000 Hz    /    5.60 s    /    134,400 PCM frames", size=10, color="#436061")
gs = fig.add_gridspec(2, 2, left=.075, right=.95, top=.78, bottom=.13,
                      hspace=.54, wspace=.40, width_ratios=[.85, 1.55], height_ratios=[1, .91])
polar = fig.add_subplot(gs[0, 0], projection="polar", facecolor="#fcfbf5")
polar.set_theta_zero_location("N")
polar.set_rlim(0, 1.54)
polar.set_rticks([])
polar.set_xticks([])
polar.spines["polar"].set_visible(False)
circ = np.linspace(0, 2*np.pi, 361)
polar.plot(circ, np.ones_like(circ), color="#9aa9a2", lw=1.4)
arc = np.deg2rad(np.linspace(94, 317, 224))
polar.plot(arc, np.full_like(arc, .80), color=red, lw=3, linestyle=(0,(2.5,2)))
for row, color in zip(boxes, palette):
    az = np.deg2rad(float(row["az_deg"]))
    polar.plot([az, az], [0, 1], color=faint, lw=.8)
    polar.scatter([az], [1], s=70, c=color, zorder=4)
    polar.text(az, 1.26, row["box"] + " · " + row["channel"], ha="center", va="center", weight="bold")
polar.text(0, 0, "+", size=15, ha="center", va="center")
polar.set_title("Physical boxes · WAV channels", pad=8, size=13, loc="center", weight="bold")
ax = fig.add_subplot(gs[0, 1], facecolor="#fcfbf5")
ax.set_title("Travel direction", loc="left", fontsize=15, weight="bold", pad=12)
t = np.arange(len(target)) / rate
unwrap = 145 + np.rad2deg(np.unwrap(np.deg2rad(target))) - target[0]
ax.plot(t[::120], unwrap[::120], color="#176b67", lw=2, label="Requested, unwrapped")
ids = np.flatnonzero(mask)[::4900]
rec = unwrap[ids] + ((readback[ids] - target[ids] + 180)%360 - 180)
ax.scatter(t[ids], rec, facecolors="#fcfbf5", edgecolors="#202c31", s=26, zorder=3, label="Measured in WAV")
ax.axhline(180, color=faint, ls="--", zorder=0)
ax.set(xlim=(0,5.6), ylim=(128,530), ylabel="Azimuth (deg)", xlabel="Time (s)")
ax.grid(axis="y", color=faint, lw=.6)
ax.legend(frameon=False, loc="upper left", fontsize=9)
curves = fig.add_subplot(gs[1, :], facecolor="#fcfbf5")
curves.set_title("Full-array gains", loc="left", fontsize=15, weight="bold", pad=12)
record = rows(DEMO/"full"/"trace.csv")
times = [float(r["time_s"]) for r in record]
for row, color in zip(boxes, palette):
    name = row["box"]
    curves.plot(times, [float(r[name]) for r in record], color=color, lw=2, label=name)
for lo, hi in missing["muted_frame_ranges_half_open"]:
    curves.axvspan(lo/rate, hi/rate, color="#edd1be", alpha=.45, lw=0, zorder=-2)
curves.set(xlabel="Time (s)", ylabel="Linear gain", xlim=(0,5.6), ylim=(-.02,1.06))
curves.grid(axis="y", color=faint, lw=.6)
curves.legend(loc="upper right", ncol=5, frameon=False, bbox_to_anchor=(1,1.24))
fig.text(.075,.054,"Broken red arc and shaded times show the 223° coverage hole when RR is unplugged.", size=10, color="#804027")
fig.savefig(DEMO/"route.png", dpi=140, facecolor=fig.get_facecolor())

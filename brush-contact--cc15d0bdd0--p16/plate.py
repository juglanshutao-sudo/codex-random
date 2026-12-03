"""Make the printable listening plate for any exported score."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle
import numpy as np
from PIL import Image
from scipy.io import wavfile
from scipy.signal import spectrogram

from brush import read_score

PAPER, INK, LIGHT = "#FAF5E9", "#262B28", "#DDD6C6"
COLORS = {"L":"#215E63", "R":"#B45336"}


def window_trace(data, low, high):
    """Clip crossing segments at the panel edges, including the final endpoint."""
    times = data[:, 0]
    begin, end = max(low, times[0]), min(high, times[-1])
    if end <= begin:
        return np.empty((0, 4))
    visible = np.r_[begin, times[(times > begin) & (times < end)], end]
    return np.column_stack([visible] + [np.interp(visible, times, column) for column in data[:, 1:].T])


def plate(folder, output):
    score = read_score(folder)
    rate, pcm = wavfile.read(folder / "performance.wav")
    strokes = defaultdict(list)
    with (folder / "trajectory.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            strokes[(row["stroke"],row["hand"])].append([float(row[k]) for k in ("seconds","x","y","pressure")])
    seconds = len(pcm) / rate
    fig = plt.figure(figsize=(11.2, 7.4), facecolor=PAPER, layout="constrained")
    gs = fig.add_gridspec(4,4, height_ratios=[0.47,2.25,1.10,1.18])
    title = fig.add_subplot(gs[0,:])
    title.axis("off")
    # Source title may include glyphs absent from the host's fonts.
    title.text(0,0.68,score["title"].split(" / ")[0],size=25,color=INK,weight="bold")
    title.text(0,0.02,f"{score['bpm']:g} beats/min   ·   {score['material']}   ·   {seconds:.2f} seconds",size=10,color=INK)
    title.text(.84,.35,"LEFT HAND",ha="right",size=10,color=COLORS["L"])
    title.text(.99,.35,"RIGHT HAND",ha="right",size=10,color=COLORS["R"])
    for part in range(4):
        ax = fig.add_subplot(gs[1,part])
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(Circle((0,0),1,facecolor="none",edgecolor=LIGHT,lw=1))
        low, high = np.array([part,part+1]) * seconds / 4
        for (_,hand), rows in strokes.items():
            whole = np.asarray(rows)
            d = window_trace(whole, low, high)
            if len(d)<2:
                continue
            xy = d[:,1:3]
            seg = np.stack((xy[:-1],xy[1:]), axis=1)
            pressure = (d[:-1,3] + d[1:,3]) / 2
            active = pressure > 0
            ax.add_collection(LineCollection(seg[active],linewidths=.5+2.9*pressure[active],color=COLORS[hand],alpha=.78))
            ax.add_collection(LineCollection(seg[~active],linewidths=.9,color=LIGHT))
            peak = whole[np.argmax(whole[:,3])]
            peak_visible = low <= peak[0] < high or peak[0] == high == whole[-1,0]
            if peak[3] > 0 and peak_visible:
                ax.scatter(peak[1],peak[2],s=15,marker="D",facecolors=PAPER,
                           edgecolors=COLORS[hand],linewidths=1.05,zorder=4)
            j = len(d)//3
            k = min(j+max(1,len(d)//18),len(d)-1)
            if np.linalg.norm(xy[k]-xy[j])>.02 and d[j,3]>.03:
                ax.annotate("",xy[k],xy[j],arrowprops={"arrowstyle":"-|>","color":COLORS[hand],"lw":1.2,"mutation_scale":11})
        ax.set_xlim(-1.03,1.03); ax.set_ylim(-1.04,1.04)
        ax.set_title(f"{low:.2f} – {high:.2f} s",fontsize=10,loc="left",color=INK)
    audio = pcm.astype(float).mean(axis=1) / 32768
    wav = fig.add_subplot(gs[2,:])
    width = max(1,len(audio)//1400)
    marks = np.arange(0,len(audio),width)
    wav.fill_between(marks/rate,np.minimum.reduceat(audio,marks),np.maximum.reduceat(audio,marks),color=COLORS["L"])
    wav.set(ylabel="PCM",xlim=(0,seconds),ylim=(-1,1))
    spec = fig.add_subplot(gs[3,:],sharex=wav)
    window = min(512,len(audio))
    f,t,s = spectrogram(audio,rate,nperseg=window,noverlap=window//2)
    spec.pcolormesh(t,f/1000,10*np.log10(s+1e-14),vmin=-85,vmax=-42,cmap="magma",shading="auto",rasterized=True)
    spec.set(ylabel="kHz",xlabel="Time (s)",ylim=(0,rate/2000))
    for ax in (wav,spec):
        ax.set_facecolor(PAPER)
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color(LIGHT)
        ax.tick_params(colors=INK,labelsize=9)
    fig.savefig(output,dpi=140)
    plt.close(fig)
    with Image.open(output) as bitmap:
        indexed = bitmap.convert("RGB").quantize(colors=224)
    indexed.save(output, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle",type=Path)
    parser.add_argument("image",type=Path)
    args = parser.parse_args()
    plate(args.bundle,args.image)

"""Recreate two geometric witnesses and their complete error profiles."""
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from chord import adaptive, bernstein, corpus, diameter, distances, uniform


def draw(path):
    curves = dict(corpus())
    ts = np.linspace(0., 1., 2049)
    fig, axs = plt.subplots(2, 2, figsize=(9, 6), height_ratios=[2.2, 1.], layout="constrained")
    for i, name in enumerate(("random-39", "random-33")):
        p = curves[name]
        reference = bernstein(p, ts)
        top, bottom = axs[:, i]
        top.plot(reference.real, reference.imag, color="#242b42", lw=2.7, label="cubic")
        top.set_title(f"{name}   •   8 segments", loc="left")
        for method, color, dash in [(uniform,"#9b5625","--"),(adaptive,"#006a75","-")]:
            knots, verts = method(p, 8)
            verts = np.array(verts)
            top.plot(verts.real, verts.imag, marker="o", ms=3, color=color, ls=dash, label=method.__name__)
            errors = np.min([distances(reference, a, b) for a,b in zip(verts, verts[1:])], axis=0)/diameter(p)
            bottom.plot(ts, errors*100, color=color, ls=dash)
            idx = int(np.argmax(errors))
            bottom.plot(ts[idx], errors[idx]*100, marker="o", ms=4, color=color)
        top.set_aspect("equal", adjustable="datalim")
        top.set(xlabel="x", ylabel="y")
        bottom.set(xlabel="Curve parameter t", ylabel="Distance (% of box diagonal)", xlim=(0,1))
        bottom.set_ylim(bottom=0)
        for ax in (top, bottom):
            ax.spines[["top","right"]].set_visible(False)
        top.legend(loc="best", frameon=False, fontsize=8)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    draw(parser.parse_args().out)

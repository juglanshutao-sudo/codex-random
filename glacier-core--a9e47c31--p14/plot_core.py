"""Draw the final column using the same layer boundaries as the sampler."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


def render(path, rows, layers):
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "glacier-core",
                         "font.family": "DejaVu Sans", "axes.edgecolor": "#8ca4a4",
                         "axes.labelcolor": "#263e46", "xtick.color": "#36515a",
                         "ytick.color": "#36515a", "font.size": 10})
    fig, (chron, dens) = plt.subplots(1, 2, sharey=True, figsize=(9, 6.5),
                                     gridspec_kw={"width_ratios": [1.3, 1]})
    fig.patch.set_facecolor("#f5f8f5")
    fig.subplots_adjust(left=.10, right=.96, top=.78, bottom=.15, wspace=.14)
    fig.text(.10,.90,"Reading a firn column", size=23, weight="bold", color="#183941")
    fig.text(.10,.85,f"Simulated at end of {rows[-1].year}  ·  {len(layers)} deposited annual layers",
             color="#36515a", size=11)
    for ax in (chron, dens):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(color="#dce6e3", linestyle=":", linewidth=.8)
        ax.set_axisbelow(True)
    age_segments = [[(l.age_top_yr,l.top_m),(l.age_base_yr,l.base_m)] for l in layers]
    chron.add_collection(LineCollection(age_segments, colors="#006b67", linewidths=2.6))
    contacts = [(0, layers[0].age_top_yr, 0.)]
    contacts.extend((a.age_base_yr, b.age_top_yr, a.base_m) for a, b in zip(layers, layers[1:]))
    contacts.append((layers[-1].age_base_yr, len(rows), layers[-1].base_m))
    for young, old, contact_depth in contacts:
        if old > young:
            chron.plot([young, old], [contact_depth, contact_depth], color="#b25227",
                       linestyle=":", lw=2.5, clip_on=False, zorder=4, gid=f"hiatus-{young}-{old}")
    chron.set_xlim(0, max(1,len(rows))*1.03)
    chron.set_ylim(layers[-1].base_m,0)
    chron.set_xlabel("Age at depth (years before final year-end)")
    chron.set_ylabel("Depth below final surface (m)")
    segments = [[(l.density_kg_m3,l.top_m),(l.density_kg_m3,l.base_m)] for l in layers]
    dens.add_collection(LineCollection(segments, colors="#355b86", linewidths=3))
    dens.autoscale_view(scalex=True, scaley=False)
    dens.set_xlabel("Layer density (kg/m³)")
    fig.text(.10,.046,"Each segment is one deposited year. Dotted age gaps mark years without retained snow.",
             fontsize=9,color="#36515a")
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)

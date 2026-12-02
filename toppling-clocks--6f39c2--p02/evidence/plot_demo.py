"""Optional static figure from the saved execution. Run from the project directory."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

runs = json.loads(Path("examples/replay.json").read_text())["runs"]
fig, axes = plt.subplots(2, 2, figsize=(8.3, 7.2), gridspec_kw={"height_ratios": [3, 2]})
fig.subplots_adjust(top=.84, hspace=.33, wspace=.27, bottom=.09)
fig.suptitle("More topplings, fewer parallel rounds", fontsize=19, ha="left", x=.10)
fig.text(.10, .90, "Two single-grain disturbances on one 5 × 5 open grid", color="#444444")
for col, (run, role) in enumerate(zip(runs, ["Boundary", "Interior"])):
    heat, bars = axes[:, col]
    heat.imshow(run["odometer"], cmap=ListedColormap(["#f6f4ee","#72b2ab","#1c575d"]),
                vmin=-.5, vmax=2.5)
    for y, row in enumerate(run["odometer"]):
        for x, count in enumerate(row):
            heat.text(x, y, str(count), ha="center", va="center",
                      color="white" if count == 2 else "#172c31")
    y, x = run["site"]
    heat.add_patch(plt.Rectangle((x-.47,y-.47),.94,.94,fill=False,edgecolor="#a63e13",lw=2.5))
    heat.set_title(f"{role} injection at ({y}, {x})")
    heat.set_xticks(range(5))
    heat.set_yticks(range(5))
    heat.set_xlabel("Topplings per cell")
    bars.bar(range(1,run["duration"]+1),run["profile"],color="#327c7d")
    bars.set_xlim(.45,8.55)
    bars.set_ylim(0,4.6)
    bars.set_xticks(range(1,9))
    bars.set_yticks(range(5))
    bars.set_xlabel("Parallel round")
    bars.set_ylabel("Active cells")
    bars.set_title(f'{run["size"]} topplings in {run["duration"]} rounds',fontsize=11)
    bars.spines[["right","top"]].set_visible(False)
fig.savefig("evidence/reversal.png", dpi=130, facecolor="white")

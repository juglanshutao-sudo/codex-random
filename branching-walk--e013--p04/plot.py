"""Optional figure for the deposited run. Needs Matplotlib and a CJK typeface."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent
font = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
if font.is_file():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
records = json.loads((ROOT/"evidence/results.json").read_text())["results"]
exact = json.loads((ROOT/"evidence/v0-exact.json").read_text())
fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.3), gridspec_kw={"width_ratios": [1.1, 1]})
fig.subplots_adjust(left=.085, right=.97, bottom=.22, top=.78, wspace=.32)
fig.suptitle("同样的尝试次数，生长抽样能省下多少方差？", x=.085, ha="left", y=.96, fontsize=18)
left, right = axes
left.set_title("每次尝试的相对方差", loc="left", pad=9)
for method, color, marker, label in (("blind", "#ab4e23", "s", "盲采"), ("growth", "#00756e", "o", "生长")):
    left.plot([r["n"] for r in exact], [r[method+"_relvar"] for r in exact], color=color, linewidth=1.6)
    left.scatter([r["n"] for r in records], [r[method]["rel_variance"] for r in records],
                 color=color, marker=marker, s=30, zorder=3, label=label)
left.set(xlim=(-1, 25), ylim=(-.13, 7.6), xlabel="链长（步）", xticks=[0, 4, 8, 14, 24],
         yticks=[0, 2, 4, 6])
left.grid(axis="y", alpha=.2)
left.legend(frameon=False, loc="upper left")
right.set_title("预登记长链的方差降幅", loc="left", pad=9)
right.axvline(50, color="#817a73", linestyle="--")
right.text(50.6, 1.42, "50% 门槛", color="#605b56")
for i, r in enumerate([r for r in records if r["lower"] is not None]):
    y = 1-i
    x, lo = 100*r["reduction"], 100*r["lower"]
    right.hlines(y, lo, x, color="#00756e", linewidth=2)
    right.plot(lo, y, "|", color="#184447", markersize=16)
    right.scatter(x, y, s=35, color="#00756e")
    right.text(lo, y-.28, f"下界 {lo:.2f}%", ha="right", color="#365153")
    right.text(x+.7, y+.08, f"{x:.2f}%", color="#005954")
right.set(xlim=(46, 84), ylim=(-.48, 1.65), yticks=[1, 0], yticklabels=["14 步", "24 步"],
          xticks=[50, 60, 70, 80], xlabel="方差降幅（%）")
right.spines["left"].set_visible(False)
right.tick_params(axis="y", length=0)
fig.text(.085, .045, "左图实线为 0–14 步的精确树枚举，点为蒙特卡罗测量。每个点含 24,576 次尝试。", fontsize=9)
fig.savefig(ROOT/"evidence/variance.png", dpi=135)

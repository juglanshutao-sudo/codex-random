"""Optional Chinese chart for the V3 equal-expected-budget comparison."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
font = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
if font.is_file():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
records = json.loads((ROOT/"evidence/v3/cost-results.json").read_text())["results"]
fig, axes = plt.subplots(1, 2, figsize=(9, 4.4), sharey=True)
fig.subplots_adjust(left=.12, right=.96, top=.77, bottom=.24, wspace=.12)
fig.suptitle("固定预算的单位会改变方差排序", x=.09, ha="left", y=.96, fontsize=18)
for ax, n in zip(axes, (14, 24)):
    rows = {r["method"]:r for r in records if r["n"] == n}
    ax.set_title(f"{n} 步", loc="left", pad=11)
    ax.axhline(1, color="#696969", ls="--", lw=1)
    for i, key in enumerate(("growth", "skip_back")):
        ratios = [rows[key][field]/rows["blind"][field] for field in ("relative_variance", "coefficient")]
        offset = -.19 if i == 0 else .19
        bars = ax.bar([offset, 1+offset], ratios, width=.32, color=("#176d71", "#bc7133")[i],
                      label=("四邻居生长", "跳过来路生长")[i])
        ax.bar_label(bars, labels=[f"{r:.2f}" for r in ratios], padding=3, fontsize=10)
    ax.set(xlim=(-.52, 1.52), ylim=(0,2.05), xticks=[0,1], xticklabels=["等尝试数", "等预期查询数"],
           yticks=[0,.5,1,1.5,2])
    ax.grid(axis="y", alpha=.13)
axes[0].set_ylabel("方差比（盲采 = 1）")
axes[1].legend(frameon=False, loc="upper left", fontsize=9)
fig.text(.09,.065,"数据来自 V3 确认样本。查询预算使用单次相对方差 × 平均集合查询数估算。", fontsize=9)
fig.savefig(ROOT/"evidence/v3/efficiency.png", dpi=140)

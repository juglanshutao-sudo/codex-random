"""Render a stand-alone scientific figure from saved results (no resimulation)."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import os

# Matplotlib can run on read-only desktops without a persistent cache.
with TemporaryDirectory(prefix="curve-hedge-figure-") as cache:
    os.environ.setdefault("MPLCONFIGDIR",cache)
    os.environ.setdefault("XDG_CACHE_HOME",cache)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    root = Path(__file__).resolve().parent
    data = json.loads((root/"evidence/sensitivity.json").read_text())
    bound = json.loads((root/"evidence/envelope.json").read_text())
    cjk = "Noto Sans CJK JP"
    # Works with DejaVu Sans alone on systems without the CJK fonts.
    use_cjk = any(entry.name==cjk for entry in matplotlib.font_manager.fontManager.ttflist)
    plt.rcParams.update({"font.family":cjk if use_cjk else "DejaVu Sans", "font.size":10,
                         "axes.spines.right": False,"axes.spines.top": False,
                         "axes.edgecolor":"#7a8284","axes.titlelocation":"left",
                         "figure.facecolor":"white", "axes.unicode_minus":False})
    def label(zh,en):
        return zh if use_cjk else en
    fig = plt.figure(figsize=(10.8,7.2),layout="constrained")
    grid = fig.add_gridspec(3,2,height_ratios=[1,0.78,0.06])
    top = [fig.add_subplot(grid[0,i]) for i in range(2)]
    styles = [("duration","#ab5024","o",label("久期匹配","Duration")),
              ("key_rates","#176275","s",label("关键期限匹配","Key rates"))]
    for ax, interval, title in zip(top,([1.,5.],[5.,12.]),
                                   (label("A   原始登记 · 1 至 5 年","A   Registered · years 1 to 5"),
                                    label("B   注册后检验 · 5 至 12 年","B   Post-registration · years 5 to 12"))):
        rows = sorted([r for r in data["interval_observations"] if r["curve"]=="rising"
                       and r["menu"]=="covered" and r["interval"]==interval],key=lambda r:r["shock_bp"])
        for field,color,marker,name in styles:
            ax.plot([r["shock_bp"] for r in rows],[r[field] for r in rows],
                    color=color,marker=marker,ms=4,lw=2,label=name)
        ax.axhline(0,color="#737b7c",ls=":",lw=1)
        ax.axvline(0,color="#a4aaab",ls=":",lw=.8)
        ax.set(title=title,xlabel=label("凸起的有符号幅度（利率基点）","Signed hump (rate bp)"),
               ylim=(-105,105),xticks=[-250,-100,0,100,250])
        ax.grid(axis="y",alpha=.14)
    top[0].set_ylabel(label("盈余（初始负债现值基点）","Surplus (bp of initial liability PV)"))
    top[0].legend(frameon=False)
    bottom = fig.add_subplot(grid[1,:])
    p = bound["positions"]["key_rates"]
    bottom.plot(p["years"],p["witness_bp"],lw=2.4,marker="o",ms=5,color="#176275")
    keys = bound["input"]["keys_years"]
    bottom.scatter(keys,[0]*len(keys),s=80,marker="D",edgecolor="white",facecolor="#262f32",
                   label=label("固定节点","Anchored key rates"),zorder=3)
    bottom.axhline(0,color="#737b7c",ls=":",lw=1)
    bottom.set(title=label("C   节点冲击均为零时，使关键期限组合一阶盈余最大的曲线",
                           "C   A maximizing curve with every key rate fixed"),
               xlabel=label("付款期限（年）","Payment time (years)"),
               ylabel=label("冲击（利率基点）","Shift (rate bp)"), xticks=[1,3,5,7,9,12])
    bottom.legend(frameon=False,loc="upper left")
    bottom.grid(axis="y",alpha=.14)
    note = fig.add_subplot(grid[2,:])
    note.axis("off")
    note.text(0,0.5,label("上倾曲线与完整覆盖菜单。图 C 的斜率上限为 25 利率基点/年。仅含 1、3 年资产时关键期限无解，该组缺值未绘。",
             "Rising curve and covered menu. Panel C slope limit: 25 rate bp/year. The 1/3-year menu has no key-rate solution and is omitted."),
             va="center", fontsize=8.5, color="#454e50")
    fig.suptitle(label("相同头寸，变更冲击位置后盈余如何变化","The same holdings under different invisible shifts"),
                 fontsize=16,fontweight="bold")
    fig.savefig(root/"evidence/curve-shifts.png",dpi=160)

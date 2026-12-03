"""从 CSV 与估计 JSON 绘制实验图；仅绘图需 matplotlib、numpy。"""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np


def table(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("results",type=Path,nargs="?",default=Path("results"))
    args.add_argument("--out",type=Path,default=Path("results/likelihood.png"))
    arg=args.parse_args()
    plt.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Noto Sans CJK SC","Noto Sans CJK JP","DejaVu Sans"],
                         "axes.unicode_minus":False,"axes.labelcolor":"#243e3c","xtick.color":"#425650","ytick.color":"#425650"})
    fig=plt.figure(figsize=(12,5.4),facecolor="#faf9f3")
    fig.text(.065,.88,"重访如何改变似然",fontsize=25,fontweight="bold",color="#203c37")
    fig.text(.066,.812,"同一批 120 个站点，依次保留前 1、2、4 访。数据由占域率 0.65、单访探测率 0.25 生成。",fontsize=11,color="#3e5650")
    gs=fig.add_gridspec(1,3,left=.066,right=.973,bottom=.225,top=.69,width_ratios=[1,1,1.25],wspace=.39)
    cmap=LinearSegmentedColormap.from_list("field",["#e7e9dc","#accab6","#629c86","#1f6158","#123a3a"])
    for idx,k in enumerate([1,4]):
        path=arg.results/f"visit{k}"
        z=table(path/"surface.csv")
        ys=sorted({float(row["p"]) for row in z})
        a=json.loads((path/"estimate.json").read_text())
        delta=np.array([float(row["delta_loglik"]) for row in z]).reshape(len(ys),-1)
        ax=fig.add_subplot(gs[idx])
        ax.pcolormesh(ys,ys,np.maximum(delta,-8),vmin=-8,vmax=0,cmap=cmap,shading="nearest",rasterized=True)
        ax.contour(ys,ys,np.maximum(delta,-9),levels=[-4,-1],colors="#faf9f3",linewidths=.7)
        if k==1:
            x=np.linspace(a['naive'],1,350)
            ax.plot(x,a['naive']/x,color="#ffbd68",linewidth=2)
        else:
            ax.scatter(a["psi"],a["p"],s=45,facecolor="#ffbd68",edgecolor="#152c29",zorder=4)
        ax.set(xlim=(0,1),ylim=(0,1),xlabel="占域率 ψ",ylabel="探测率 p",aspect="equal")
        ax.set_title(f"{k} 访   "+("等高的曲线" if k==1 else "单一峰值"),loc="left",fontsize=13,fontweight="bold")
    ax=fig.add_subplot(gs[2],facecolor="#faf9f3")
    for k,color,style in [(1,"#425951",":"),(2,"#bb7032","--"),(4,"#176758","-")]:
        rows=table(arg.results/f"visit{k}"/"profile.csv")
        ax.plot([float(r["p"]) for r in rows],[float(r["delta_loglik"]) for r in rows],
                color=color,linewidth=2,ls=style,label=f"{k} 访")
    ax.set(xlim=(0,1),ylim=(-8,.55),xlabel="固定的探测率 p",ylabel="相对对数似然")
    ax.set_title("沿探测率的剖面",loc="left",fontsize=13,fontweight="bold")
    ax.legend(frameon=False,ncol=3,loc="lower center",fontsize=9,handlelength=1.5,columnspacing=.6)
    ax.grid(axis="y",alpha=.20)
    ax.spines[["top","right"]].set_visible(False)
    fig.text(.066,.090,"深色靠近最大值，白线表示比最大值低 1 和 4 个对数单位。金色标出最大值集合。右图每一点均已对占域率取最大值。",fontsize=10,color="#38524b")
    fig.text(.066,.036,"模型假设：季内占域状态封闭；站点独立；各站各访的探测率相同，给定占域后各访独立，无假阳性。",fontsize=9,color="#38524b")
    fig.savefig(arg.out,dpi=130)
    plt.close(fig)


if __name__=="__main__":
    main()

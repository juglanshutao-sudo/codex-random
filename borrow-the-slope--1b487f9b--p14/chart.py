"""Render the training and paired evaluation figure from exported records."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from slope import Learner, greedy, rollout

def chinese_font():
    for family in ("Noto Sans CJK SC","Noto Sans CJK JP","Microsoft YaHei","PingFang SC","SimHei"):
        try:
            font_manager.findfont(family,fallback_to_default=False)
        except ValueError:
            continue
        plt.rcParams["font.family"]=family
        plt.rcParams["axes.unicode_minus"]=False
        return
    raise SystemExit("作图需要安装 Noto Sans CJK、微软雅黑、苹方或黑体之一。")

def result_table(ax, data):
    rows={(r['condition'],r['policy'],int(r['seed'])):r for r in data}
    labels=[];cells=[]
    for name, label, seeds in [('SARSA','SARSA',[11,29,47]),('momentum','顺速度',[11]),('zero-feedback','零奖励',[11])]:
        for seed in seeds:
            labels.append(label+' · '+str(seed) if name=='SARSA' else label)
            line=[]
            for condition in ['standard','headwind']:
                r=rows[condition,name,seed]
                line.extend([f"{r['goals']}/{r['n']}",f"{float(r['mean_capped']):.2f}"])
            cells.append(line)
    ax.axis('off')
    ax.set_title("D   从同一组起点能否到顶？",loc="left")
    matrix=ax.table(cellText=[[l,*vals] for l,vals in zip(labels,cells)],
                    colLabels=['策略 / 种子','标准\n到顶数','标准\n均步','联合扰动\n到顶数','联合扰动\n均步'],
                    colWidths=[.24,.18,.18,.20,.20],cellLoc='center',bbox=[.0,.25,1,.67])
    matrix.auto_set_font_size(False);matrix.set_fontsize(9)
    for (r,c),cell in matrix.get_celld().items():
        cell.set_edgecolor('white')
        cell.set_facecolor('#d5e3df' if r==0 else ('#f3f1e9' if r%2 else '#faf9f5'))
        if c in (1,3) and r:
            cell.get_text().set_weight('bold')
    ax.text(0,.13,'每行 24 个共同起点。均步计入所有试车，失败按 200 步。',transform=ax.transAxes,fontsize=9)
    ax.text(0,.05,'两项基线在三个种子的输出一致，各显示一次。',transform=ax.transAxes,fontsize=9)
    return cells

def render(data,dest):
    chinese_font()
    models=[Learner.load(data/f"SARSA.{seed}.json") for seed in (11,29,47)]
    fig,axs=plt.subplots(2,2,figsize=(11.6,7.7),layout="constrained")
    fig.suptitle("借坡学车　/　训练、动作与到顶结果",fontsize=19,ha="left",x=.025)
    ax=axs[0,0]
    for m,color in zip(models,["#174953","#cc5f26","#687a37"]):
        h=[r["steps"] for r in m.history]
        ax.plot(range(10,len(h)+1),[sum(h[i-10:i])/10 for i in range(10,len(h)+1)],color=color,label=str(m.seed))
    ax.set_title("A   从试错到缩短行程",loc="left")
    ax.set(xlabel="训练回合",ylabel="步数（十回合滑动均值）")
    ax.legend(title="种子",ncols=3,fontsize=8)
    ax=axs[0,1]
    palette=["#c46540","#f0dfad","#336778"]
    def action(x,v):
        return greedy(models[0].values(models[0].tiles((x,v))))
    ax.imshow([[action(-1.2+(i+.5)*1.8/120,-.07+(j+.5)*.14/72) for i in range(120)]
               for j in range(72)],extent=(-1.2,.6,-.07,.07),aspect="auto",origin="lower",
               cmap=ListedColormap(palette),vmin=0,vmax=2,interpolation="nearest")
    ax.set_title("B   位置与速度决定的动作 / 种子 11",loc="left")
    ax.set(xlabel="位置",ylabel="速度")
    ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(palette,["左推","滑行","右推"])],loc="lower center",ncols=3,fontsize=8)
    ax=axs[1,0]
    for cond,ct,ls in [("standard","标准","-"),("headwind","联合扰动","--")]:
        for rule,rt,color in [("learned","学习策略","#174953"),("momentum","顺速度","#cc5f26")]:
            rows=rollout(models[0],-.5,cond,rule)
            ax.plot([0]+[r["step"] for r in rows],[-.5]+[r["next_x"] for r in rows],
                    ls=ls,color=color,label=f"{rt}·{ct}")
    ax.axhline(.5,color="#777",lw=.6)
    ax.text(2,.53,'目标 0.50',color="#555",fontsize=8)
    ax.set_ylim(-1.27,.72)
    ax.set_title("C   从 −0.50 静止出发 / 种子 11",loc="left")
    ax.set(xlabel="时间步",ylabel="位置")
    ax.legend(loc='lower center',fontsize=7,ncols=2)
    with (data/"summary.csv").open() as f:
        result_table(axs[1,1],list(csv.DictReader(f)))
    for ax in axs.flat:
        ax.spines[["top","right"]].set_visible(False)
    fig.savefig(dest,dpi=135)
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("dest",type=Path)
    a=p.parse_args()
    render(a.data,a.dest)

"""Render measured line amplitudes for the fifteen decoded release chapters."""
from figures import COLORS, INK, ZH, plt

def draw(chapters, path):
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.95), sharey=True)
    fig.subplots_adjust(left=.135,right=.97,top=.75,bottom=.195,wspace=.18)
    fig.text(.057,.916,"同句五听" if ZH else "Five listenings",fontsize=25,weight="bold")
    fig.text(.059,.84,"在发行文件中测量同一个音。圆点为差频，三角为和频。越靠右，谱线越强。"
             if ZH else "Same note in each excerpt. Circle: difference. Triangle: sum.",fontsize=11)
    chapters_zh=("I  水线显影","II  倒流","III  底栖")
    for part,ax in enumerate(axes):
        rows=chapters[part*5:part*5+5]
        name=chapters_zh[part] if ZH else ("I  Waterline","II  Reverse","III  Below")[part]
        ax.set_title(f"{name}     {rows[0]['delta_hz']:.1f} Hz",loc="left",fontsize=11,pad=13)
        for i,row in enumerate(rows):
            for key,offset,marker,color in (("delta_dBFS",.08,"o",COLORS[2]),("sum_dBFS",-.09,"^",COLORS[0])):
                x=row[key]; y=4-i+offset
                ax.plot((-160,x),[y,y],color=color,alpha=.28,linewidth=.9)
                ax.scatter(x,y,color=color,s=40,marker=marker,zorder=3)
        ax.set_xlim(-163,0);ax.set_ylim(-.55,4.5);ax.set_xticks([-160,-120,-80,-40,0])
        ax.grid(axis="x",linestyle=":",alpha=.3);ax.spines[["left","bottom"]].set_alpha(.32)
        ax.tick_params(axis="both",labelsize=9);ax.set_xlabel("dBFS",fontsize=10)
    labels=("线性相加","双边带","滤出低音","合奏关低音","原合奏") if ZH else (
        "Linear sum","Product","Lower sideband","Bass muted","Concert")
    axes[0].set_yticks([4,3,2,1,0],labels)
    fig.text(.065,.056,"每栏测量窗、原始数值及整章重建误差见 edit-audit.json。" if ZH
             else "Window bounds and reconstruction measurements: edit-audit.json",fontsize=9,color=INK)
    fig.savefig(path,dpi=150)
    plt.close(fig)

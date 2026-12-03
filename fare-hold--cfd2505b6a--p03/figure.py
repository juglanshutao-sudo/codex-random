"""从发布 CSV 制作双栏结果图；计算过程无绘图库依赖。"""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager


def read_rows(path):
    with path.open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def render(data, target):
    curves = read_rows(data / 'curves.csv')
    signal = read_rows(data / 'signal_grid.csv')
    fonts = ['Noto Sans CJK JP', 'Noto Sans CJK SC', 'Microsoft YaHei', 'PingFang SC']
    for family in fonts:
        if any(font.name == family for font in font_manager.fontManager.ttflist):
            plt.rcParams['font.family'] = [family, 'DejaVu Sans']
            break
    else:
        raise SystemExit('重画中文图需要任一种字体：' + '、'.join(fonts))
    plt.rcParams.update({'axes.unicode_minus': False, 'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.edgecolor': '#9ba9a5',
                         'axes.labelcolor': '#3c4f4b', 'xtick.color': '#42524e', 'ytick.color': '#42524e'})
    fig, (a,b) = plt.subplots(1, 2, figsize=(11.2, 4.8), dpi=155)
    fig.subplots_adjust(left=.08, right=.97, top=.72, bottom=.19, wspace=.3)
    fig.patch.set_facecolor('#faf9f3')
    fig.text(.075,.91,'同均值的两种误判',size=21,weight='bold',color='#183d37')
    fig.text(.075,.845,'每班 8 座   /   低价 4   /   高价 10   /   全部期望按需求概率加权',size=10,color='#56675e')
    for ax in (a,b):
        ax.set_facecolor('#faf9f3')
        ax.grid(axis='y',color='#d6dcd6',lw=.7)
        ax.set_axisbelow(True)
    a.set_title('01   多留一席，真实收入怎样变？',loc='left',fontsize=12,weight='bold',pad=12)
    for shape,name,c,style in [('point','固定 4 人','#1d6859','-'),('binomial','二项需求','#6b6886','--'),('burst','0 或 8 人','#b05731','-.')]:
        group = [r for r in curves if (r['capacity'], r['low'], r['truth']) == ('8','4',shape)]
        x = [int(r['hold']) for r in group]
        y = [float(Fraction(r['revenue'])) for r in group]
        a.plot(x,y,label=name,color=c,linewidth=2,ls=style)
        a.plot(x[y.index(max(y))],max(y),'o',color=c,markersize=6)
    a.set(xlabel='保护席数（圆点为最优）', ylabel='每班期望收入', xticks=[0,2,4,6,8], ylim=(29,63))
    a.legend(loc='upper left', ncol=3,frameon=False,fontsize=8,columnspacing=.9,handlelength=1.6)
    b.set_title('02   相信标志，值得多少？',loc='left',fontsize=12,weight='bold',pad=12)
    sub = [r for r in signal if Fraction(r['forecast_accuracy']) == Fraction(9,10)]
    x = [100*float(Fraction(r['truth_accuracy'])) for r in sub]
    y = [float(Fraction(r['net'])) for r in sub]
    b.axhline(0,color='#69766f',lw=1)
    b.plot(x,y,c='#174f45',lw=2.5)
    b.fill_between(x,y,0,where=[v<=0 for v in y],color='#edc9af')
    b.fill_between(x,y,0,where=[v>=0 for v in y],color='#a7cdbe')
    b.plot([60],[0],marker='o',c='#174f45')
    b.annotate('60% 打平',(60,0),(44,7),fontsize=9,ha='center',arrowprops=dict(arrowstyle='-',color='#506c63'))
    b.set(xlabel='标志实际匹配率（%）', ylabel='相比最佳固定保护的收入增量', xlim=(0,100),xticks=range(0,101,20),ylim=(-27,20))
    fig.text(.075,.046,'左图三种模型平均都是 4 人；右图把预测匹配率固定为 90%，逐一更换真实关联强度。',size=9,color='#56675e')
    target.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(target, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == '__main__':
    base = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=base/'evidence')
    parser.add_argument('--out', type=Path, default=base/'figures'/'decisions.png')
    args = parser.parse_args()
    render(args.data,args.out)

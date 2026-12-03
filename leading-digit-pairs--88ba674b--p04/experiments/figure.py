"""Draw a projection sheet from a saved run. Requires matplotlib and NumPy."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager, pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np


def draw(case, output):
    langfont = next((f.name for f in font_manager.fontManager.ttflist
                     if 'Noto Sans CJK' in f.name), None)
    if not langfont:
        raise SystemExit("渲染讲义需要 Noto Sans CJK 字体。")
    plt.rcParams.update({'font.family': langfont, 'axes.unicode_minus': False})
    observed = np.array(case['observed']) / (case['length'] - 1)
    rotation = np.array(case['rotation'])
    shuffle = np.mean([r['counts_row_major'] for r in case['shuffles']], axis=0)
    shuffle = shuffle.reshape(9, 9) / (case['length'] - 1)
    cmap = LinearSegmentedColormap.from_list('teal', ['#f1f2ed', '#93d0be', '#287e75', '#073c43'])
    norm = Normalize(0, max(observed.max(), rotation.max(), shuffle.max()) * 100)
    fig = plt.figure(figsize=(13.2, 6.9), facecolor='#faf9f3')
    fig.text(.055, .923, f"{case['base']} 的幂：相邻两项的首位会怎样配对？", fontsize=26, color='#122f33')
    fig.text(.055, .860, f"从指数 {case['start']} 起，连续 {case['length']:,} 项，共 {case['length'] - 1:,} 个相邻对。"
             "横轴是下一项首位，纵轴是当前首位。", fontsize=12, color='#42595a')
    panels = [(observed, '原序列 · 实际频率'), (rotation, '旋转模型 · 极限频率'),
              (shuffle, f"打乱顺序 · {case['repetitions']} 次均值")]
    for panel, (values, title) in enumerate(panels):
        ax = fig.add_axes([.060 + .325 * panel, .285, .265, .507])
        im = ax.imshow(values * 100, cmap=cmap, norm=norm, interpolation='nearest')
        ax.set_title(title, fontsize=15, loc='left', color='#123f41', pad=11)
        ax.set_xticks(range(9), range(1, 10))
        ax.set_yticks(range(9), range(1, 10))
        ax.tick_params(length=0, colors='#415659', labelsize=10)
        ax.set_xticks(np.arange(-.5, 9), minor=True)
        ax.set_yticks(np.arange(-.5, 9), minor=True)
        ax.grid(which='minor', color='#faf9f3', linewidth=1)
        ax.tick_params(which='minor', bottom=False, left=False)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.add_patch(Rectangle((-.5, -.5), 9, 1, fill=False, edgecolor='#ac5b32', linewidth=2))
    cax = fig.add_axes([.060, .208, .25, .018])
    fig.colorbar(im, cax=cax, orientation='horizontal', ticks=np.linspace(0, norm.vmax, 4),
                 format='%.1f')
    cax.tick_params(length=2, labelsize=9)
    fig.text(.330, .204, '颜色表示占全部相邻对的百分比（%），三图使用同一刻度。', color='#435354', fontsize=11)
    possible = '、'.join(str(i) for i, p in enumerate(rotation[0], 1) if p > 0)
    fig.text(.057, .103, f"读橙框这一行：当前首位为 1，原顺序在理论上可能接到 {possible}。",
             fontsize=16, color='#733c24')
    fig.text(.057, .051, '重排使用完全相同的一组数字。观察右图这一行，问学生顺序的改变保留了哪些频数。', fontsize=11, color='#435354')
    fig.savefig(output, dpi=120, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    draw(json.loads(args.case.read_text(encoding='utf-8')), args.output)

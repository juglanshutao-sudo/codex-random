"""Export precise figures from recorded CLI results, not browser screenshots."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import PercentFormatter


def save(fig, out, name):
    fig.savefig(out / (name + '.png'), dpi=170, facecolor=fig.get_facecolor())
    fig.savefig(out / (name + '.svg'), facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='evidence/demo')
    parser.add_argument('--out', default='evidence/demo')
    args = parser.parse_args()
    source, out = Path(args.input), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((source / 'results.json').read_text())
    boundaries = json.loads((source / 'boundaries.json').read_text())
    paper, ink = '#f6f3eb', '#223b3e'
    colors = {'fixed': '#99a5a2', 'gear': '#d3944c', 'fastcdc': '#286b67'}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'text.color': ink, 'axes.labelcolor': ink,
                         'xtick.color': ink, 'ytick.color': ink,
                         'axes.edgecolor': '#d8d6cd', 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.facecolor': paper,
                         'svg.hashsalt': 'boundary-vault-1'})
    modes, cases = ['fixed', 'gear', 'fastcdc'], ['raw', 'csv', 'png', 'zip']
    lookup = {(r['case'], r['mode']): r for r in data['summary']}
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.8), facecolor=paper)
    fig.subplots_adjust(left=.08, right=.97, top=.73, bottom=.22, wspace=.25)
    fig.text(.08, .93, 'BOUNDARY VAULT / MEASURED HISTORY', fontsize=10, weight='bold')
    fig.text(.08, .86, 'Reuse depends on what changes.', fontsize=23, weight='bold')
    fig.text(.08, .795, '36 restored versions  /  identical histories and storage format  /  2–8–64 KiB profile', fontsize=10)
    for j, mode in enumerate(modes):
        x = [i + (j - 1) * .23 for i in range(4)]
        values = [lookup[c, mode]['deduplicated_fraction'] * 100 for c in cases]
        axes[0].bar(x, values, width=.205, color=colors[mode], label=mode)
        for xx, yy in zip(x, values):
            axes[0].text(xx, yy + 1.5, f'{yy:.0f}', ha='center', fontsize=8)
        stored = [lookup[c, mode]['repository_file_growth'] / lookup[c, mode]['input_history_bytes'] * 100 for c in cases]
        axes[1].bar(x, stored, width=.205, color=colors[mode])
    for ax in axes:
        ax.set_xticks(range(4), ['Raw', 'CSV', 'PNG', 'ZIP'])
        ax.grid(axis='y', color='#dedbd1', linewidth=.6)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter(PercentFormatter())
    axes[0].set(title='Duplicate raw bytes avoided', ylim=(0, 76))
    axes[1].set(title='Stored bytes / input history', ylim=(0, 115))
    fig.legend(handles=[Patch(facecolor=colors[m], label=m) for m in modes],
               loc='lower left', bbox_to_anchor=(.07, .095), ncol=3, frameon=False)
    fig.text(.08, .055, 'Stored bytes include object headers and tree/snapshot metadata, after optional zlib compression.', fontsize=9)
    fig.text(.08, .025, 'Original compact fixtures; one run per condition. These results do not establish general throughput or backup quality.', fontsize=9)
    save(fig, out, 'comparison')

    fig, ax = plt.subplots(figsize=(11.4, 6.5), facecolor=paper)
    fig.subplots_adjust(left=.17, right=.97, top=.71, bottom=.2)
    fig.text(.07, .92, 'BOUNDARY VAULT / CONTENT-DEFINED CUTS', fontsize=10, weight='bold')
    fig.text(.07, .855, '137 new bytes. Which blocks survive?', fontsize=22, weight='bold')
    fig.text(.07, .79, 'First 128 KiB of the raw-data fixture. Each separator is a real chunk boundary.', fontsize=10)
    y_ticks, y_labels = [], []
    for index, mode in enumerate(modes):
        base = next(r for r in boundaries if r['mode'] == mode and r['version'] == 0)
        changed = next(r for r in boundaries if r['mode'] == mode and r['version'] == 1)
        existing = {c['id'] for c in base['chunks']}
        for version, row in enumerate((base, changed)):
            y = (2 - index) * 2.6 + (1 - version) * .8
            y_ticks.append(y + .27)
            y_labels.append(mode + (' · original' if version == 0 else ' · inserted'))
            offset = 0
            for chunk in row['chunks']:
                if offset >= 128 * 1024:
                    break
                width = min(chunk['size'], 128 * 1024 - offset) / 1024
                color = '#c4cac5' if version == 0 else ('#286b67' if chunk['id'] in existing else '#c87646')
                ax.add_patch(Rectangle((offset / 1024, y), width, .54,
                                       facecolor=color, edgecolor=paper, linewidth=1))
                offset += chunk['size']
    ax.set(xlim=(0, 128), ylim=(-.35, 6.9), xlabel='Byte offset (KiB)')
    ax.set_xticks(range(0, 129, 16))
    ax.set_yticks(y_ticks, y_labels)
    ax.tick_params(axis='y', length=0, pad=10)
    ax.spines['left'].set_visible(False)
    fig.legend(handles=[Patch(facecolor='#c4cac5', label='Original block'),
                        Patch(facecolor='#286b67', label='Exact SHA-256 reuse'),
                        Patch(facecolor='#c87646', label='New content block')],
               loc='lower left', bbox_to_anchor=(.07, .07), ncol=3, frameon=False)
    fig.text(.07, .035, 'Chunk identity is SHA-256 of bytes; Gear determines only the cut. Rendered from actual CLI manifests.', fontsize=9)
    save(fig, out, 'boundaries')
    print(f'Saved comparison and boundary figures in {out}.')


if __name__ == '__main__':
    main()

"""Render the optional research figure from the exported observations."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


def draw(source, destination):
    with source.open(encoding='utf-8', newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['family'] == 'main']
    fig, ax = plt.subplots(figsize=(8.6, 4.9), layout='constrained')
    ax.axvspan(1e8, 1e24, color='#e6eaf5')
    for key, color in [('plain_rel_error', '#91411c'), ('comp_rel_error', '#0d7069')]:
        nonzero = [r for r in rows if float(r[key])]
        zeros = [r for r in rows if not float(r[key])]
        ax.scatter([float(r['kappa']) for r in nonzero], [float(r[key]) for r in nonzero],
                   color=color, s=9, alpha=.6, zorder=3)
        ax.scatter([float(r['kappa']) for r in zeros], [1e-21] * len(zeros),
                   color=color, marker='|', s=30)
    ax.axhline(1e-6, color='#45526d', linestyle='--', linewidth=.8)
    ax.set(xscale='log', yscale='log', xlabel='Coefficientwise condition number',
           ylabel='Relative error against exact factored value', ylim=(1e-23, 1e58))
    ax.set_yticks([1e-21, 1e-16, 1e-6, 1, 1e10, 1e20, 1e30, 1e40, 1e50],
                  ['exact', '10⁻¹⁶', '10⁻⁶', '1', '10¹⁰', '10²⁰', '10³⁰', '10⁴⁰', '10⁵⁰'])
    ax.grid(axis='y', color='#d6dbdc', linewidth=.5)
    ax.spines[['right', 'top']].set_visible(False)
    ax.set_title('Cancellation near a repeated root', loc='left', fontsize=16)
    handles = [Line2D([], [], linestyle='', marker='o', color=c, label=label)
               for c, label in [('#91411c', 'Ordinary Horner'), ('#0d7069', 'One compensation pass')]]
    handles.append(Patch(facecolor='#e6eaf5', label='Registered condition range'))
    ax.legend(handles=handles, loc='upper left', frameon=False)
    fig.savefig(destination, dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('figure', type=Path)
    args = parser.parse_args()
    draw(args.cases, args.figure)

"""Generate static, shareable plates from exported evidence. Use a writable Matplotlib cache."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm

INK = '#172d32'
MUTED = '#4b666a'
GREEN = '#007966'
RED = '#ad4832'
PAPER = '#f7f6f1'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.labelcolor':MUTED,
                     'xtick.color':MUTED,'ytick.color':MUTED,'axes.edgecolor':'#abbbb8',
                     'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':PAPER,
                     'figure.facecolor':PAPER,'font.size':10, 'savefig.dpi':140})


def title(fig, heading, subtitle):
    fig.text(.055, .91, heading, fontsize=24, fontweight='bold', color=INK)
    fig.text(.056, .865, subtitle, fontsize=11, color=MUTED)


def crop(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def single(path, target):
    row = json.loads((path/'result.json').read_text())
    with np.load(path/'frames.npz',allow_pickle=False) as f:
        frames = f['frames']
    with np.load(path/'maps.npz',allow_pickle=False) as f:
        maps = {key:f[key] for key in ('fixed','shared','known')}
    with (path/'profile.csv').open() as f:
        profile = list(csv.DictReader(f))
    fig = plt.figure(figsize=(10, 7))
    title(fig, 'Four frames, one inferred step',
          f"True step {row['step']:g}°   /   harmonic ratio {row['harmonic']:g}   /   phase span {row['span']:g} rad   /   noise SD {row['noise']:g}")
    lo, hi = frames.min(), frames.max()
    for i, frame in enumerate(frames):
        ax = fig.add_axes([.055+i*.103,.596,.095,.126])
        ax.imshow(frame,cmap='gray',vmin=lo,vmax=hi,interpolation='nearest')
        crop(ax)
        ax.set_title(f'Frame {i+1}',loc='left',fontsize=10)
    fig.text(.055,.772,'Recorded intensities',fontsize=15,fontweight='bold')
    fig.text(.055,.553,f'All four images use {lo:.2f}–{hi:.2f} intensity units.',fontsize=9,color=MUTED)
    ax = fig.add_axes([.56,.57,.383,.18])
    xx = [float(r['step_deg']) for r in profile]
    yy = np.sqrt([float(r['projected_mse']) for r in profile])
    ax.plot(xx, yy, color=GREEN, lw=2)
    ax.axvline(row['step'],ls='--',color=RED,lw=1.2,label='True step')
    if row['step_hat_deg'] is not None:
        ax.scatter(row['step_hat_deg'],row['profile_residual_rms'],s=45,color=GREEN,zorder=4,label='Fit')
    ax.set_xlim(60,120)
    ax.set_ylim(0,max(.025,max(yy)*1.15))
    ax.set(xlabel='Candidate step (degrees)',ylabel='Residual RMS')
    ax.legend(frameon=False,fontsize=8,loc='upper right')
    fig.text(.56,.772,'Residual profile',fontsize=15,fontweight='bold')
    fig.text(.055,.426,'Absolute phase error',fontsize=16,fontweight='bold')
    cmap = plt.get_cmap('magma').copy()
    cmap.set_bad('#bcc9c7')
    for i, (method,label) in enumerate([('fixed','Fixed 90°'),('shared','Shared fit'),('known','Known step')]):
        ax = fig.add_axes([.055 + i*.249,.148,.213,.192])
        im = ax.imshow(np.abs(maps[method]),vmin=0,vmax=.5,cmap=cmap,interpolation='nearest',aspect='auto')
        crop(ax)
        ax.set_title(label,fontsize=11,loc='left')
        value = row[method+'_rmse_rad']
        ax.set_xlabel(f'RMSE  {value:.3f} rad' if value is not None else 'Step undetermined',fontsize=10)
    bar = fig.colorbar(im,cax=fig.add_axes([.837,.153,.017,.178]),extend='max',ticks=[0,.25,.5])
    bar.set_label('Absolute error (rad)')
    estimate = row['step_hat_deg']
    status = f'{estimate:.2f}°' if estimate is not None else 'undetermined (flat profile)'
    fig.text(.055,.047,f"Fitted step {status}   ·   Gray marks unavailable estimates   ·   {row['valid_pixels']} / {row['total_pixels']} pixels above contrast threshold",fontsize=10,color=MUTED)
    fig.savefig(target)
    plt.close(fig)


def atlas(path, target):
    with (path/'sweep.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    fig = plt.figure(figsize=(10, 5.8))
    title(fig,'Where does self-calibration help?',
          'Paired phase RMSE gain in radians  ·  true step 102°  ·  positive values favor the shared fit')
    for i, sigma in enumerate([0,.01,.04]):
        ax = fig.add_axes([.075+i*.313,.27,.237,.42])
        matrix = np.empty((3,3))
        for y,s in enumerate([0,.12,4.8]):
            for x,h in enumerate([0,.04,.14]):
                gains = [float(r['paired_gain_rad']) for r in rows if float(r['step'])==102 and
                         float(r['noise'])==sigma and float(r['span'])==s and float(r['harmonic'])==h]
                matrix[y,x] = np.median(gains)
        im = ax.imshow(matrix,cmap='BrBG',norm=TwoSlopeNorm(vmin=-.32,vcenter=0,vmax=.32),aspect='auto')
        for j in range(3):
            for k in range(3):
                val = matrix[j,k]
                ax.text(k,j,f'{val:+.2f}',ha='center',va='center',color='white' if abs(val)>.22 else INK,fontsize=12)
        ax.set_xticks(range(3),['0','.04','.14'])
        ax.set_yticks(range(3),['0','.12','4.8'] if i==0 else [])
        if i==0: ax.set_ylabel('Phase span (rad)')
        ax.set_xlabel('Harmonic ratio')
        ax.set_title(f'Noise SD {sigma:g}',loc='left',fontweight='bold')
    bar = fig.colorbar(im,cax=fig.add_axes([.63,.10,.30,.023]),orientation='horizontal',ticks=[-.32,0,.32],extend='both')
    bar.set_label('Fixed RMSE − shared RMSE (rad)')
    fig.text(.056,.106,'Median of five paired seeds at positive noise.',color=MUTED)
    fig.text(.056,.065,'Noise-free cells show one deterministic result.',color=MUTED)
    fig.savefig(target)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind', choices=['case','atlas'])
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    (single if args.kind=='case' else atlas)(args.input,args.output)

"""Locked synthetic target study and visual summaries."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from raster import boundaries, scan, strips, save_dots


TONES = [24, 42, 69, 97, 158, 186, 213, 231]
HEIGHTS = [8, 16, 31, 64]
PHASES = [0, 7]


def targets():
    y, x = np.indices((144, 160))
    for tone in TONES:
        yield f'flat-{tone:03d}', np.full(x.shape, tone, dtype='uint8')
    yield 'ramp', np.rint(16 + 223*x/(x.shape[1]-1)).astype('uint8')
    yield 'edge', np.where(x > 46 + 0.47*y, 201, 42).astype('uint8')


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def measured(pixels, dots, seams, height):
    err = dots.astype(float) - pixels / 255.0
    filtered = gaussian_filter(err, 2.0, radius=8, mode='reflect')
    # Select seam positions at least eight rows from each outside edge.
    safe = [s for s in seams if s >= 8 and s < len(err) - 8]
    if not safe or pixels.shape[1] <= 16:
        raise ValueError('too few interior pixels or seams for measurement')
    bands = np.concatenate([filtered[s:s+4, 8:-8] for s in safe])
    profiles = []
    for s in safe:
        for offset in range(-4, 4):
            band = filtered[s + offset, 8:-8]
            profiles.append(dict(seam_y=s, offset=offset, mean=float(band.mean()),
                                 rmse=float(np.sqrt(np.mean(band**2)))))
    # Unwindowed DFT over an integer number of strips. This identifies exact
    # horizontal band-period harmonics; natural image structure is not a flat-field noise PSD.
    first = safe[0]; count = (len(err) - first - 8) // height
    spectral = None
    if count:
        central = err[first:first+count*height, 8:-8]
        power = np.abs(np.fft.fft2(central - central.mean()))**2
        total = power.sum()
        spectral = float(power[count::count, 0].sum()/total) if total else 0.
    return dict(seam_rmse=float(np.sqrt(np.mean(bands**2))),
                signed_mean=float(err.mean()), seam_count=len(safe),
                comb_energy_fraction=spectral), profiles


def study(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    imgdir = out/'images'; imgdir.mkdir(exist_ok=True)
    results, profiles, packed = [], [], {}
    for label, pixels in targets():
        packed['src_'+label] = pixels
        reference, _ = scan(pixels, 0, len(pixels))
        packed['full_'+label] = np.packbits(reference, axis=1)
        if label in ('flat-042', 'edge', 'ramp'):
            Image.fromarray(pixels).save(imgdir/f'{label}-source.png')
            save_dots(imgdir/f'{label}-full.png', reference)
        for height in HEIGHTS:
            for phase in PHASES:
                seams = boundaries(len(pixels), height, phase)
                for mode in ('carry','reset'):
                    dots = strips(pixels, height, phase, mode)
                    key = dict(target=label, strip=height, phase=phase, mode=mode)
                    metrics, profile = measured(pixels, dots, seams, height)
                    results.append(dict(**key, unequal_pixels=int(np.count_nonzero(dots!=reference)), **metrics))
                    profiles.extend(dict(**key, **point) for point in profile)
                    packed[f'{label}_{height}_{phase}_{mode}'] = np.packbits(dots, axis=1)
                    if label in ('flat-042', 'edge', 'ramp') and height == 16 and phase == 0 and mode == 'reset':
                        save_dots(imgdir/f'{label}-reset.png', dots)
    write_csv(out/'measurements.csv', results)
    write_csv(out/'profiles.csv', profiles)
    np.savez_compressed(out/'rasters.npz', **packed)
    primary = [r for r in results if r['target'].startswith('flat-') and r['strip']==16]
    ratios = []
    for a,b in zip(primary[::2], primary[1::2]):
        assert (a['target'],a['phase'],a['mode'])==(b['target'],b['phase'],'carry') and b['mode']=='reset'
        ratios.append((b['seam_rmse']/a['seam_rmse']) - 1)
    excess = float(np.median(ratios))
    max_bias = max(abs(r['signed_mean']) for r in primary if r['mode']=='reset')
    summary = dict(primary_pairs=len(ratios), median_relative_excess=excess,
                   max_absolute_reset_bias=max_bias, pairs_meeting_25pct=sum(v>=.25 for v in ratios),
                   exact_carry_cells=sum(r['unequal_pixels']==0 for r in results if r['mode']=='carry'),
                   total_carry_cells=len(results)//2, effect_met=excess>=.25,
                   bias_met=max_bias<.01, hypothesis_supported=bool(excess>=.25 and max_bias<.01))
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    make_figure(out, results, profiles, summary)
    return summary


def make_figure(out, results, profiles, summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'#fbfaf6','axes.facecolor':'#fbfaf6'})
    fig = plt.figure(figsize=(11.2, 8.1), layout='constrained')
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.13])
    colors = {'carry':'#176176','reset':'#ae4529'}
    for col, mode in enumerate(['carry','reset']):
        ax = fig.add_subplot(grid[0,col])
        name = 'full' if mode=='carry' else 'reset'
        with Image.open(out/'images'/f'flat-042-{name}.png') as image:
            ax.imshow(np.array(image, dtype=float)[23:61,40:122], cmap='gray',vmin=0,vmax=1,
                      extent=(40,122,61,23),interpolation='nearest', aspect='equal')
        for yy in [32,48]:
            ax.plot([38.5],[yy],marker='>',color='#cb603c',clip_on=False,markersize=5)
        ax.set_title(('Full raster / exact carry' if col==0 else 'Zero-state restart')+'  ·  tone 42/255', loc='left',fontweight='bold')
        ax.set_ylabel('Image row'); ax.set_xlabel('Image column')
    ax=fig.add_subplot(grid[1,0])
    for mode in colors:
        p=[r for r in profiles if r['target']=='flat-042' and r['strip']==16 and r['phase']==0 and r['mode']==mode]
        offsets=range(-4,4)
        ax.plot(offsets,[100*np.mean([r['mean'] for r in p if r['offset']==k]) for k in offsets],
                'o-',color=colors[mode],label=mode.title(),markersize=4)
    ax.axvline(-.5, ls=':',color='#777'); ax.axhline(0,lw=.7,color='#999'); ax.legend(frameon=False)
    ax.set(title='Mean tone around the join  ·  42/255',xlabel='Rows from start of next strip',ylabel='Filtered signed error (percentage points)')
    ax=fig.add_subplot(grid[1,1]); ax.axhline(25,color='#777',ls='--',label='25% threshold'); ax.axhline(0,color='#bbb',lw=.7)
    for phase,marker,color in [(0,'o','#453766'),(7,'x','#c16a3b')]:
        rows=[r for r in results if r['target'].startswith('flat-') and r['strip']==16 and r['phase']==phase]
        values=[100*(b['seam_rmse']/a['seam_rmse']-1) for a,b in zip(rows[::2],rows[1::2])]
        ax.plot(TONES,values,marker,ms=6,color=color,label=f'Phase {phase}')
    ax.set(title='Post-join RMSE change  ·  all primary pairs',xlabel='Input tone (8-bit linear)',ylabel='Reset excess over exact carry (%)'); ax.legend(frameon=False)
    fig.suptitle('What does a print strip remember?',fontsize=21,fontweight='bold',x=.02,ha='left')
    fig.savefig(out/'plate.png',dpi=130); plt.close(fig)

"""Optional figure rendering, requires Matplotlib. Run from project directory."""
from collections import defaultdict
import csv
from pathlib import Path
import statistics

import matplotlib.pyplot as plt
from matplotlib import ticker

root=Path(__file__).resolve().parent/'evidence/run'
groups=defaultdict(list)
tile_bytes={}
window_bytes={}
with (root/'sizes.csv').open() as f:
    for r in csv.DictReader(f):
        if r['group']=='primary':
            groups[r['method'],float(r['pulse'])].append(
                8*int(r['archive_bytes'])/(int(r['width'])*int(r['height'])))
        if r['group']=='tile_sweep' and r['method']=='tilepatch':
            tile_bytes[int(r['tile'])]=int(r['archive_bytes'])
with (root/'reads.csv').open() as f:
    for r in csv.DictReader(f):
        if r['group']=='tile_sweep' and r['method']=='tilepatch' and r['window']=='interior':
            window_bytes[int(r['tile'])]=int(r['bytes_read'])
fig,(a,b)=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
colors=['#007475','#d27439','#505476']
for (method,label),color in zip([('tilepatch','TilePatch'),('predzlib','Predicted zlib'),('zlib','Tiled zlib')],colors):
    rates=[.001,.01,.05]
    a.plot(range(3),[statistics.median(groups[method,r]) for r in rates],'-o',color=color,label=label)
a.set(xticks=range(3),xticklabels=['0.1%','1%','5%'],xlabel='Probability of replacing a sample',ylabel='Archive bits per sample',title='Median of 5 seeded rasters')
a.legend(frameon=False,fontsize=8)
for d,label,c in [(tile_bytes,'Full archive',colors[0]),(window_bytes,'Cold 7 × 6 window',colors[1])]:
    b.plot(range(4),[d[s]/1024 for s in [8,16,32,64]],'-o',label=label,color=c)
b.set(xticks=range(4),xticklabels=['8','16','32','64'],xlabel='Tile edge (samples)',ylabel='KiB',title='Seed 37 · 1% pulses')
b.legend(frameon=False,fontsize=8)
for ax in (a,b):
    ax.grid(axis='y',alpha=.22)
    ax.spines[['top','right']].set_visible(False)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True,nbins=5))
fig.savefig(root/'comparison.png',dpi=160)

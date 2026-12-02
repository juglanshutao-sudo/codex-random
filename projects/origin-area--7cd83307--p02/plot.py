"""Optional publication-figure export; requires matplotlib."""
import csv
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

root = Path(__file__).resolve().parent
source = Path(sys.argv[1]) if len(sys.argv)>1 else root/"evidence/main/by_offset.csv"
output = Path(sys.argv[2]) if len(sys.argv)>2 else root/"evidence/frontier.png"
with source.open() as f:
    cells = {(r["family"],int(r["offset"]),r["method"]):r for r in csv.DictReader(f)}
offsets = sorted({o for _,o,_ in cells})
series = [("raw","arithmetic_fail","Raw · arithmetic"),
          ("compensated","arithmetic_fail","Compensated · arithmetic"),
          ("translated","arithmetic_fail","Translated · arithmetic"),
          ("neighbor","arithmetic_fail","Neighbor · arithmetic"),
          ("translated","input_fail","World storage · input"),
          ("local_input","total_fail","Local input · total")]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9})
fig, axes = plt.subplots(3,1,figsize=(10.8,8.1),sharex=True)
fig.subplots_adjust(left=.25,right=.975,bottom=.12,top=.845,hspace=.59)
fig.text(.033,.955,"Where a polygon loses its area",size=23,weight="bold",color="#182e3c")
fig.text(.036,.905,"Cells show the percentage of paired rings crossing 1% error, measured against original area.",size=11)
cmap = LinearSegmentedColormap.from_list("teal",["#eff6f4","#8bcabd","#167b74","#073b4c"])
for ax, (family,title) in zip(axes,[("rectangle","Rectangle"),("notch","Notched parcel"),("sliver","Thin diagonal parcel")]):
    rates = [[100*int(cells[family,o,method][field])/int(cells[family,o,method]["cases"])
              for o in offsets] for method,field,_ in series]
    ax.imshow(rates,aspect="auto",vmin=0,vmax=100,cmap=cmap,interpolation="nearest")
    for i,row in enumerate(rates):
        for j,val in enumerate(row):
            ax.text(j,i,f"{val:g}",ha="center",va="center",size=8,color="white" if val>=55 else "#163c3d")
    ax.set_title(title,loc="left",fontweight="bold",size=12)
    ax.set_yticks(range(len(series)),[s[2] for s in series])
    ax.tick_params(length=0,pad=6)
    for spine in ax.spines.values():
        spine.set_visible(False)
axes[-1].set_xticks(range(len(offsets)),["0" if o==0 else f"$2^{{{o.bit_length()-1}}}$" for o in offsets])
axes[-1].set_xlabel("Sampled coordinate offset on each axis (coordinate units)",labelpad=8)
fig.text(.035,.028,"Binary64  /  Both windings per seed  /  Cell values in percent  /  Full measurements in raw.csv",size=8,color="#455d67")
fig.savefig(output,dpi=150)

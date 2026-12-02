"""Render observational checks from the archived cards and cadence ledger."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE=Path(__file__).resolve().parent
cards=json.loads((HERE/"m67.json").read_text())["sources"]
with (HERE/"kepler-cadences.csv").open() as stream:
    rows=list(csv.DictReader(stream))
used=[r for r in rows if int(r["quality"])==0]
rejected=[r for r in rows if int(r["quality"])!=0]
t0=float(rows[0]["time_bkjd"])
ratio=np.array([float(r["ratio"]) for r in used])
fig, (sky, time)=plt.subplots(1,2,figsize=(10.5,4.4),layout="constrained")
for card,color in zip(cards,["#8c3026","#24628a","#5c694b"]):
    az=np.arange(8)*45+22.5
    trace=np.array(card["sky_direction"]["sector_medians"])-card["sky_median"]
    sky.plot(az,trace,"o-",ms=4,lw=1.5,label=card["id"],color=color)
sky.axhline(0,color="#656565",lw=.8,ls="--")
sky.set(xticks=[0,90,180,270,360],xlabel="Sector angle from detector +x (degrees)",
        ylabel="Sector median − annular median (plate units)",title="M67  ·  Sky around each source")
sky.legend(frameon=False)
time.scatter([24*(float(r["time_bkjd"])-t0) for r in used],1e6*(ratio/np.median(ratio)-1),
             color="#24628a",s=14,label="Quality flag = 0")
time.axhline(0,color="#656565",lw=.8,ls="--")
time.plot([24*(float(r["time_bkjd"])-t0) for r in rejected],[.035]*len(rejected),
          "|",color="#994b33",ms=8,transform=time.get_xaxis_transform(),label="Excluded cadence")
time.set(xlabel="Hours since first cadence",ylabel="Circle / optimal flux relative to median (ppm)",
         title="KIC 8462852  ·  Aperture agreement")
time.legend(frameon=False,loc="center right",fontsize=8)
for axis in (sky,time):
    axis.spines[["top","right"]].set_visible(False)
    axis.grid(axis="y",lw=.4,alpha=.35)
fig.savefig(HERE/"observation-checks.png",dpi=150)

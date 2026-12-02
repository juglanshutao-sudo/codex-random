"""Optional preview from the actual track and exported station ledger."""
import csv
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

root = Path(__file__).resolve().parents[1]
pts = ET.parse(root/"examples/stone-mountain.gpx").findall(".//{*}trkpt")
with (root/"evidence/stone-final/stations.csv").open() as f:
    rows = list(csv.DictReader(f))
lat0, lon0 = float(pts[0].get("lat")),float(pts[0].get("lon"))
def xy(lat, lon):
    return (math.radians(lon-lon0)*6371008.8*math.cos(math.radians(lat0)),
            math.radians(lat-lat0)*6371008.8)

path = [xy(float(p.get("lat")),float(p.get("lon"))) for p in pts]
stations = [xy(float(r["lat"]),float(r["lon"])) for r in rows]
fig, ax = plt.subplots(figsize=(7.5,6.7),layout="constrained")
fig.patch.set_facecolor("#fbfaf6")
ax.set_facecolor("#fbfaf6")
ax.plot(*zip(*path),color="#246377",linewidth=1.9,zorder=2)
ax.scatter(*zip(*stations),s=40,color="#e0a14b",edgecolor="#42311c",linewidth=.7,zorder=3)
for index,offset in [(0,(-8,-18)),(2,(-20,8)),(4,(8,8)),(6,(9,0)),(8,(7,-15)),(10,(8,-14)),(11,(7,2))]:
    label = "START" if index==0 else "END" if index==11 else f'{float(rows[index]["segment_m"]):,.0f} m'
    ax.annotate(label,stations[index],xytext=offset,textcoords="offset points",fontsize=8,
                ha="right" if offset[0]<0 else "left",color="#234048",
                bbox={"facecolor":"#fbfaf6","edgecolor":"none","pad":1},zorder=4)
ax.set(xlabel="East from start (m)",ylabel="North from start (m)",aspect="equal")
ax.set_title("Stone Mountain Cherokee Trail",loc="left",fontsize=18,fontweight="bold",pad=25)
ax.text(0,1.015,"2,400 recorded fixes   ·   250 m grid   ·   2,647.61 m along track",transform=ax.transAxes,fontsize=9)
ax.xaxis.set_major_locator(MultipleLocator(200))
ax.yaxis.set_major_locator(MultipleLocator(200))
ax.grid(color="#d8ddd7",linewidth=.65)
ax.margins(x=.28,y=.11)
for spine in ax.spines.values(): spine.set_color("#abb9b8")
fig.text(.99,.002,"HikeAlong (2026) · CC BY 4.0 · local tangent-plane display",ha="right",fontsize=7,color="#425955")
fig.savefig(root/"evidence/stone-stations.png",dpi=140)

"""Draw the checked-in comparison from the actual audit bundles."""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as PlotPath
from matplotlib.patches import PathPatch

ROOT = Path(__file__).resolve().parent
PAPER, INK, TEAL, LINE, GOLD = "#f7f5ed", "#213c3c", "#378980", "#c3ccc2", "#aa642f"
plt.rcParams.update({"font.family":"DejaVu Sans", "text.color":INK})


def panel(ax, scale=1):
    ax.set_aspect(scale)
    ax.set_anchor("C")
    ax.set_axis_off()


def draw_area(ax, case):
    path = ROOT / "evidence" / case / "areas.geojson"
    surface = json.loads(path.read_text())["features"][0]
    for polygon in surface["geometry"]["coordinates"]:
        vertices, codes = [], []
        for ring in polygon:
            vertices.extend(ring)
            codes.extend([PlotPath.MOVETO] + [PlotPath.LINETO] * (len(ring)-2) + [PlotPath.CLOSEPOLY])
        ax.add_patch(PathPatch(PlotPath(vertices, codes), facecolor="#aad6c7", edgecolor=INK, lw=1.4))
    ax.autoscale_view()
    ax.margins(0.10)


def member_lines(ax, source, ids, **style):
    root = ET.parse(ROOT/"examples"/source).getroot()
    nodes = {n.get("id"):(float(n.get("lon")),float(n.get("lat"))) for n in root.findall("node")}
    for way in root.findall("way"):
        if int(way.get("id")) in ids:
            positions = [nodes[n.get("ref")] for n in way.findall("nd")]
            ax.plot(*zip(*positions), **style)


fig = plt.figure(figsize=(12, 6.4), facecolor=PAPER)
fig.text(0.052, 0.87, "Relation Rings", fontsize=31, weight="bold")
fig.text(0.054, 0.80, "From OSM member ways to checked surfaces and repair coordinates", fontsize=13)
for x in (0.365, 0.686):
    fig.add_artist(plt.Line2D([x,x],[0.20,0.70], transform=fig.transFigure,color=LINE, lw=1))

ax = fig.add_axes([0.05,0.22,0.30,0.47])
panel(ax, 1/math.cos(math.radians(43.6)))
draw_area(ax, "monaco")
ax.annotate("N", xy=(0.82,0.90), xytext=(0.82,0.68), xycoords="axes fraction",
            ha="center", fontsize=9, arrowprops={"arrowstyle":"->", "color":INK})
fig.text(.052,.71,"Monaco boundary",weight="bold", fontsize=16)
fig.text(.052,.185,"14 outer ways  /  519 nodes",fontsize=10)
fig.text(.052,.145,"Relation 1124039, including its waters",fontsize=9)
ax = fig.add_axes([0.390,0.24,0.26,0.43])
panel(ax)
draw_area(ax,"adjacent-holes")
member_lines(ax,"adjacent-holes.osm",{785801,785802},color=GOLD,lw=1,ls="--")
fig.text(.39,.71,"An island between holes",weight="bold", fontsize=16)
fig.text(.39,.185,"2 inner ways  /  2 output polygons",fontsize=10)
fig.text(.39,.145,"Dashed lines trace the source hole boundaries.",fontsize=9)
ax = fig.add_axes([0.71,0.24,0.235,0.43])
panel(ax)
member_lines(ax,"fieldwork.osm",{10},color=TEAL,lw=2.8)
member_lines(ax,"fieldwork.osm",{13},color=GOLD,lw=2.8,ls="--")
issues=json.loads((ROOT/"evidence/fieldwork/issues.geojson").read_text())["features"]
markers={f["properties"]["node_id"]:f["geometry"]["coordinates"] for f in issues if f["properties"]["relation_id"]==92}
for node, (x,y) in markers.items():
    ax.scatter(x,y, c=PAPER, edgecolors=INK,s=72,linewidths=1.8,zorder=4)
    ax.annotate(f"node {node}",(x,y), xytext=(8,9 if node==1 else -12),
                textcoords="offset points", fontsize=9, ha="left" if node==1 else "right")
ax.margins(.1)
fig.text(.71,.71,"A gap caused by a role",weight="bold", fontsize=16)
fig.text(.71,.185,"Way 10 outer  /  way 13 inner (dashed)",fontsize=10)
fig.text(.71,.145,"Both roles terminate at the same two node IDs.",fontsize=9)
fig.text(.052,.060,"Boundary geometry © OpenStreetMap contributors (ODbL).  |  Hole fixture: Jochen Topf, osm-testdata #785.  |  Role example: synthetic.",fontsize=8)
fig.savefig(ROOT/"evidence/relation-rings.png",dpi=150,facecolor=PAPER)

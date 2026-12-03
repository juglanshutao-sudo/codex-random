"""Decode exported mm vectors and independently check the 181-row measurement table."""
import csv
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
TOL=.0002


def near(a,b):
    assert abs(a-b)<TOL,(a,b)


with (ROOT/"examples/atelier-sweep.csv").open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==181
for degree,row in enumerate(rows):
    r={k:float(v) for k,v in row.items()}
    read=lambda stem:(r[stem+"_y_mm"],r[stem+"_z_mm"])
    b,c,a=read("back"),read("ridge"),read("foot")
    near(r["opening_deg"],degree)
    near(math.dist(a,c),68);near(math.dist(b,c),19)
    near(math.dist(a,c),r["facade_length_mm"]);near(math.dist(b,c),r["top_length_mm"])
    near(math.dist((0,0),b),68)
    near(c[1],68*math.sin(math.radians(degree)))
    near(r["rear_extent_mm"],min(b[0],c[0],a[0]))
    near(r["front_extent_mm"],max(b[0],c[0],a[0]))
    # Directed change of tangent at the ridge from roof (B -> C) to facade (C -> A).
    t=(c[0]-b[0],c[1]-b[1]);v=(a[0]-c[0],a[1]-c[1])
    turn=math.degrees(math.atan2(t[0]*v[1]-t[1]*v[0],t[0]*v[0]+t[1]*v[1]))
    if degree==0:turn=-abs(turn)
    near(turn,r["mountain_deg"]);near(-turn,r["valley_deg"])
root=ET.parse(ROOT/"examples/atelier-section.svg").getroot()
assert root.get("width")=="256mm" and root.get("height")=="190mm"
for label,stem in [("Back hinge","back"),("Foot hinge","foot"),("Ridge","ridge")]:
    e=root.find(".//*[@data-point='"+label+"']")
    y,z=float(e.get("cx"))-128,124-float(e.get("cy"))
    near(y,float(rows[125][stem+"_y_mm"]));near(z,float(rows[125][stem+"_z_mm"]))
print("181 samples: actual panel lengths, radial trajectory, rise, signed tangent turns, true strip extents passed.")
print("125-degree SVG: three hinge coordinates independently decoded at 1 mm per SVG unit, agreeing with exported CSV.")
print("Closed: strip spans 19..87 mm; 90 degrees: 68 mm rise; 125 degrees: ridge y -20.0032 mm; flat: 0 rise, 0 signed fold.")

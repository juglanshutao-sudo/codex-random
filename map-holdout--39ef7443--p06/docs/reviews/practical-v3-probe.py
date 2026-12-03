"""Verify directed seams, circle exclusion, and IIIF crop coordinates offline."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def command(doc, folder, origin, radius):
    run = subprocess.run([sys.executable, str(ROOT/"map_holdout.py"), str(doc), "--origin", *map(str,origin),
                          "--out", str(folder), "--neighbor-radius-px", str(radius)], capture_output=True,text=True)
    assert run.returncode == 0,run.stderr


def table(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


with tempfile.TemporaryDirectory() as tmp:
    temp = Path(tmp)
    for name,radius,origin in (("boston",150,[-71.06,42.36]),("saigon",2800,[106.7,10.78])):
        doc = ROOT/"examples"/name/"annotation.json"
        data = json.loads(doc.read_text())
        a = data["items"][0] if "items" in data else data
        xy = [next(iter(f["properties"].values())) for f in a["body"]["features"]]
        folder=temp/name
        command(doc,folder,origin,radius)
        nbr = table(folder/"neighborhood.csv")
        single = table(folder/"points.csv")
        _,top = nbr[0],int(nbr[0]["point"])
        for r in nbr:
            i = int(r["point"])-1
            removed = [j+1 for j,v in enumerate(xy) if math.dist(v,xy[i])<=radius]
            assert list(map(int,r["withheld_points"].split()))==removed
            assert int(r["training_count"]) == len(xy)-len(removed)
        for r in single+nbr:
            i=int(r["point"])-1
            left,top_px,w,h=map(int,r["crop_region"].split(","))
            assert (left+float(r["mark_in_crop_x"]),top_px+float(r["mark_in_crop_y"])) == tuple(xy[i])
            assert 0 < w <=301 and 0 < h <=301 and r["crop_region"] in r["crop_url"]
        print(name,len(nbr),"neighborhood memberships and two crop tables OK", "top",top, nbr[0]["withheld_points"],
              round(float(nbr[0]["held_m"]),3),nbr[0]["crop_url"])
        if name=="boston":
            assert top==1 and float(nbr[0]["held_m"])>14.54
            print("single point 1",next(r['held_m'] for r in single if r['point']=='1'))
    for sign in (-1,1):
        a = json.loads((ROOT/"examples/saigon/annotation.json").read_text())
        a["target"]={"source":"urn:local:sheet"}
        marks=[((1,1),(179.999,.001)),((0,0),(179.999,0)),((2,0),(-179.997,0)),
               ((0,2),(179.999,.002)),((2,2),(-179.997,.002))]
        a["body"]["features"]=[dict(type="Feature",properties=dict(resourceCoords=xy),geometry=dict(type="Point",
                               coordinates=[lon*sign,lat])) for xy,(lon,lat) in marks]
        p=temp/"source.json";p.write_text(json.dumps(a))
        folder=temp/str(sign);command(p,folder,(180,0),.1)
        for name in ("neighborhood.geojson","vectors.geojson"):
            feats=json.loads((folder/name).read_text())["features"]
            f=next(f for f in feats if f["properties"]["point"]==1)
            geom=f["geometry"];x,y=geom["coordinates"]
            assert geom["type"]=="MultiLineString" and x[0][0]==179.999*sign
            assert x[1][0]==180*sign and y[0][0]==-180*sign and x[1][1]==y[0][1]
            assert abs(y[1][0]+sign*179.999)<1e-9 and abs(f["properties"]["held_m"]-222.639)<.001
            print(name,"direction", sign,"seams", x[1], y[0],"m",round(f["properties"]["held_m"],3))

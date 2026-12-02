"""Probe actual grayscale PDF pixels along independently reconstructed crossing axes."""
import csv
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
PORT = {"N":(0,.5), "E":(.5,0), "S":(0,-.5), "W":(-.5,0)}


def raster(pdf, temp):
    base = temp/"readback"
    subprocess.run(["pdftoppm","-f","1","-l","1","-singlefile","-gray","-scale-to-x","2100",
                    "-scale-to-y","2970",str(pdf),str(base)],check=True,capture_output=True)
    data = base.with_suffix(".pgm").read_bytes()
    header = re.match(rb"P5\s+(\d+)\s+(\d+)\s+255\n",data)
    assert header and tuple(map(int,header.groups())) == (2100,2970)
    pixels = data[header.end():]
    assert len(pixels) == 2100*2970
    return pixels


def curve(row, rings, sectors):
    col,ring = int(row["sector"])-1,int(row["ring"])-1
    ex, ey = PORT[row["enter"]]
    # Crossing tiles have two straight axes before annular deformation.
    def point(t):
        c = col + (1-2*t)*ex
        r = 100 + (ring+.5+(1-2*t)*ey)*138/rings
        a = (c+.5)*2*math.pi/sectors - math.pi/2 + .36*(r-100)/138
        return 350+r*math.cos(a), 500+r*math.sin(a)
    return point


def probe(folder, temp, rings, sectors):
    root = ET.parse(folder/"plate-ink.svg").getroot()
    with (folder/"crossings.csv").open() as f:
        rows = list(csv.DictReader(f))
    lower = [row for row in rows if row["pass"] == "under"]
    lifted = [e.get("d").count("M")-1 for e in root.iter() if (e.get("id") or "").startswith("ink-strand-")]
    assert sum(lifted) == len(lower)
    inks = {value for el in root.iter() for key,value in el.attrib.items() if key in {"fill","stroke"}}
    for color in inks - {"none"}:
        assert len(color) == 7 and len(set([color[1:3],color[3:5],color[5:7]])) == 1, color
    pixels = raster(folder/"plate-ink.pdf",temp)
    def tone(p):
        x,y = p
        return pixels[int(y*3)*2100+int(x*3)]
    widths = []
    for row in rows:
        point = curve(row,rings,sectors)
        if row["pass"] == "over":
            assert max(tone(point(i/100)) for i in range(15,86)) < 100, row
        else:
            for sign in (-1,1):
                locations = [point(.5+sign*i/1000) for i in range(401)]
                samples = [tone(p) for p in locations]
                # Read outward: dark upper cord, a clear paper gap, dark lower cord again.
                assert samples[0] < 100 and samples[-1] < 100, row
                whites = [i for i,v in enumerate(samples) if v >= 235]
                assert whites and min(samples[whites[0]:whites[-1]+1]) >= 175, row
                gap = math.dist(locations[whites[0]],locations[whites[-1]])
                assert gap > .55, (row,gap)
                widths.append(gap)
    darkness = 1-sum(pixels)/(255*len(pixels))
    print(f"{rings} × {sectors}: {len(lower)} geometric pen lifts; {len(lower)} uninterrupted upper lines, "
          f"{len(widths)} visible side gaps (smallest white run {min(widths):.2f} drawing units). "
          f"Full-page mean darkness {darkness:.2%}.")
    return darkness


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as stage:
        temp = Path(stage)
        sample = ROOT/"examples/orchid"
        light = probe(sample,temp,3,20)
        pigment = raster(sample/"folio.pdf",temp)
        dark = 1-sum(pigment)/(255*len(pigment))
        assert light < dark/3
        print(f"Orchid grayscale light absorption proxy: pigment {dark:.2%}, line proof {light:.2%}.")
        dense = temp/"dense"
        tiles = temp/"dense.tiles"
        tiles.write_text(("X"*32+"\n")*6)
        subprocess.run([sys.executable,"-B",str(ROOT/"press.py"),"make","--tiles",str(tiles),
                        "--out",str(dense),"--pdf"],check=True,capture_output=True)
        probe(dense,temp,6,32)

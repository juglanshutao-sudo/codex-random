"""Exercise the public entry points, file grammar, and polar seam geometry."""
import csv
import json
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from engraving import Engraving
from knot import BORDERS, Diagram, seeded_tiles

ROOT = Path(__file__).resolve().parent


def run(*args, ok=True):
    p = subprocess.run([sys.executable, str(ROOT/"press.py"), *map(str,args)],
                       capture_output=True, text=True, env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
    assert (p.returncode == 0) == ok, (args,p.stdout,p.stderr)
    return p.stdout + p.stderr


def geometry():
    maximum = 0
    for rows, cols in ((1,6),(3,20),(6,32)):
        for border in BORDERS:
            d = Diagram(seeded_tiles("seams", rows, cols, "drift"),border)
            art = Engraving(d)
            for loop in d.loops:
                for s, following in zip(loop, loop[1:]+loop[:1]):
                    here, after = art.tile(s)(1), art.tile(following)(0)
                    cap = art.cap(s)
                    errors = ([math.dist(here,cap(0)),math.dist(cap(1),after)] if cap
                              else [math.dist(here,after)])
                    maximum = max(maximum,*errors)
    assert maximum < 1e-9
    print(f"Maximum computed centreline join distance: {maximum:.3g} artwork units across nine fields.")


def continuation(tmp):
    grid = tmp/"all-x.tiles"
    grid.write_text(("X"*32+"\n")*6)
    out = tmp/"dense"
    run("make","--tiles",grid,"--out",out)
    with (out/"crossings.csv").open() as f:
        rows = [row for row in csv.DictReader(f) if row["strand"] == "1"]
    for i, expected in enumerate((1,176,31)):
        row = rows[i*90]
        assert (int(row["crossing"]),row["pass"]) == (expected,"over")
        xml = ET.parse(out/f"strand-01-{i+1:02}.svg")
        location = f"ring {row['ring']}, sector {row['sector']}, port {row['enter']}"
        assert f"{location}. Follow the arrow to +{expected}." in "".join(xml.getroot().itertext())
        arrow = xml.find(".//*[@id='entry-arrow']")
        x,y,ang = map(float,re.findall(r"[-+]?\d+(?:\.\d+)?",arrow.get("transform")))
        ex,ey = {"N":(0,.5),"E":(.5,0),"S":(0,-.5),"W":(-.5,0)}[row["enter"]]
        def chart(t):
            c = int(row["sector"])-1 + ex*(1-2*t)
            r = 100+(int(row["ring"])-.5+ey*(1-2*t))*23
            a = (c+.5)*math.tau/32-math.pi/2 + .36*(r-100)/138
            return r*math.cos(a),r*math.sin(a)
        a,b = chart(0),chart(.07)
        wanted = math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        assert math.dist(a,(x,y)) < .008 and abs(wanted-ang) < .006
    print("Dense 6 × 32: all three entry arrows, actual coordinates, directions, ports and local crossing headers agree with visits 1 / 91 / 181 (+1 / +176 / +31).")


def run_checks(tmp):
    out = tmp/"A"
    run("make","--out",out)
    copy = tmp/"B"
    run("replay",out/"recipe.json","--out",copy)
    assert {f.name:f.read_bytes() for f in out.iterdir()} == {f.name:f.read_bytes() for f in copy.iterdir()}
    report = json.loads((out/"structure.json").read_text())
    with (out/"crossings.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert (report["ports_traced"],report["visits"],len(rows)) == (240,44,44)
    for row in rows:
        v = report["components"][int(row["strand"])-1]["cyclic_visits"][int(row["visit"])-1]
        assert int(row["crossing"]) == abs(v) and row["pass"] == ("over" if v>0 else "under")
    assert "already exists" in run("make","--out",out,ok=False)
    assert not (tmp/"invalid").exists()
    for filename,txt in (("bad.txt","XXXX\n"),("bad.json",'{"schema":"unknown"}')):
        file = tmp/filename
        file.write_text(txt)
        args = ("make","--tiles",file) if file.suffix == ".txt" else ("replay",file)
        run(*args,"--out",tmp/"invalid",ok=False)
        assert not (tmp/"invalid").exists()
    grid = tmp/"field"
    grid.write_text("LLLLLL\n")
    run("make","--tiles",grid,"--out",tmp/"zero")
    assert len((tmp/"zero"/"crossings.csv").read_text().splitlines()) == 1
    # One long thread forces a continuation leaf with a verified visit interval.
    long_grid = tmp/"long.txt"
    long_grid.write_text("\n".join(seeded_tiles("2",6,32,"drift")))
    long_dir = tmp/"long"
    run("make","--tiles",long_grid,"--out",long_dir)
    readouts = json.loads((long_dir/"structure.json").read_text())["components"]
    assert max(len(x["cyclic_visits"]) for x in readouts) > 90
    for strand in readouts:
        length = len(strand["cyclic_visits"])
        pages = max(1,math.ceil(length/90))
        leaves = sorted(long_dir.glob(f'strand-{strand["strand"]:02}-*.svg'))
        assert len(leaves) == pages
        for i, leaf in enumerate(leaves):
            root = ET.parse(leaf).getroot()
            assert (root.get("width"),root.get("height")) == ("210mm","297mm")
            if length:
                assert f"Visits {i*90+1}–{min((i+1)*90,length)} of {length}." in ''.join(root.itertext())
    print("CLI: byte-identical SVG/CSV/JSON replay, signed CSV audit, malformed input, existing destination, no-crossing and multi-page fields passed.")


if __name__ == "__main__":
    geometry()
    with tempfile.TemporaryDirectory() as directory:
        run_checks(Path(directory))
        continuation(Path(directory))

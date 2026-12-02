"""Exercise the public entry points, file grammar, and polar seam geometry."""
import csv
import json
import math
import os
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

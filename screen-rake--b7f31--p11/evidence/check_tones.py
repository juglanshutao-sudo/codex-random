"""Render a real exported SVG using Inkscape and measure central swatches."""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="screen-rake-instrument-") as tmp:
    work = Path(tmp)
    levels = [255,223,191,159,127,95,63,31,0]
    src = np.full((300,300),255,dtype=np.uint8)
    for i, value in enumerate(levels):
        col,row = i%3,i//3
        src[100*row:100*(row+1),100*col:100*(col+1)] = value
    Image.fromarray(src).save(work/"steps.png")
    config = dict(image="steps.png",paper_mm=[144,144],margin_mm=0,angles_deg=[20,107,63],
                  black_point=0,white_point=255,gamma=1,nib_mm=.36,spacing_mm=.8)
    (work/"job.json").write_text(json.dumps(config))
    info = json.loads(subprocess.check_output([sys.executable,str(root/"screen_rake.py"),
                      "render",str(work/"job.json"),str(work/"job.svg")]))
    env = dict(os.environ, XDG_CONFIG_HOME=str(work/"config"), XDG_CACHE_HOME=str(work/"cache"))
    subprocess.run(["inkscape",str(work/"job.svg"),"--export-type=png","--export-width=2304",
                    "--export-background=white","--export-background-opacity=1",
                    "--export-filename="+str(work/"proof.png")],check=True,capture_output=True,env=env)
    proof = np.asarray(Image.open(work/"proof.png").convert("L"),dtype=float)/255
    rows = []
    for i, gray in enumerate(levels):
        x,y=768*(i%3),768*(i//3)
        measured = 1-float(proof[y+64:y+704,x+64:x+704].mean())
        target = info["modeled_peak_coverage"] * (1-gray/255)
        rows.append(dict(gray=gray, target=round(target,5), coverage=round(measured,5),
                         error=round(measured-target,5)))
    print(json.dumps(rows,indent=2))
    if not all(a["coverage"]<b["coverage"] for a,b in zip(rows,rows[1:])):
        raise SystemExit("tone wedge reversed")
    if max(abs(r["error"]) for r in rows) > .035:
        raise SystemExit("coverage error above 0.035")

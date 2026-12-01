"""Reopen the supplied SVG in Inkscape and check actual ink against the model."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# The geometry runtime and Pillow may live in different Python installations.
PYTHON = os.environ.get("NIB_PYTHON", "/usr/bin/python3")
with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp)
    source = ROOT/"examples/folio.json"
    subprocess.run([PYTHON,"-B",str(ROOT/"nib.py"),"export",str(source),
                    str(target/"folio.svg"),"--proof",str(target/"proof.svg")],check=True)
    assert (target/"folio.svg").read_bytes() == (ROOT/"examples/folio.svg").read_bytes()
    assert (target/"proof.svg").read_bytes() == (ROOT/"examples/press-proof.svg").read_bytes()
    area = float(subprocess.check_output([PYTHON,"-B","-c",
        "import json;from foundry import silhouette;print(silhouette(json.load(open('examples/folio.json'))).GetArea())"],cwd=ROOT))
    w,h=json.loads(source.read_text())["size"]
    env = dict(os.environ,INKSCAPE_PROFILE_DIR=tmp,XDG_CACHE_HOME=tmp)
    subprocess.run(["inkscape",str(target/"folio.svg"),"-o",str(target/"folio.png"),"-w",str(w*4)],
                   env=env,check=True,stderr=subprocess.DEVNULL)
    img = Image.open(target/"folio.png").convert("RGBA")
    assert img.size == (w*4,h*4)
    alpha = img.getchannel("A"); counts = alpha.histogram()
    measured = sum(v*n for v,n in enumerate(counts))/(255*16)
    assert alpha.getpixel((0,0)) == 0 and counts[255] > 0
    assert abs(measured-area)/area < .006, (measured,area)
    print(f"RGBA {img.width} × {img.height}; 4× rendered ink {measured:.3f} u²; model {area:.3f} u²; "
          f"relative difference {100*abs(measured-area)/area:.3f}%. Both exports match the distributed SVGs.")

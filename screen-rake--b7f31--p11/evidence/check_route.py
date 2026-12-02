"""Compare serialized SVG segments, actual Inkscape proofs and travel."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
demo = root/"examples"
with tempfile.TemporaryDirectory(prefix="screen-rake-route-") as tmp:
    work = Path(tmp)
    recipe = json.loads((demo/"headland.rake.json").read_text())
    recipe['image'] = str(demo/recipe['image'])
    env = dict(os.environ, XDG_CONFIG_HOME=str(work/"config"), XDG_CACHE_HOME=str(work/"cache"))
    reports, geometries, proofs = {}, [], []
    for route in ("scan", "short"):
        recipe['route'] = route
        config = work/(route+'.json')
        config.write_text(json.dumps(recipe))
        svg = work/(route+'.svg')
        reports[route] = json.loads(subprocess.check_output(
            [sys.executable, str(root/"screen_rake.py"), "render", str(config), str(svg)]))
        passes = []
        for g in ET.parse(svg).getroot().findall('{*}g'):
            strokes = Counter()
            for p in g:
                m,x,y,l,u,v = p.get("d").split()
                assert (m,l) == ("M","L")
                strokes[tuple(sorted(((float(x),float(y)),(float(u),float(v)))))] += 1
            passes.append((g.get('id'),strokes))
        geometries.append(passes)
        proof = work/(route+'.png')
        subprocess.run(["inkscape",str(svg),"--export-type=png","--export-width=1100",
                        "--export-background=white","--export-background-opacity=1",
                        "--export-filename="+str(proof)],check=True,env=env,capture_output=True)
        proofs.append(np.asarray(Image.open(proof).convert("L"),dtype=int))
    diff = np.abs(proofs[0]-proofs[1])
    scan,short = reports['scan'],reports['short']
    result = dict(scan_travel_mm=scan['between_paths_mm'],short_travel_mm=short['between_paths_mm'],
                  reduction_pct=round(100*(1-short['between_paths_mm']/scan['between_paths_mm']),2),
                  same_undirected_paths_by_layer=geometries[0]==geometries[1],
                  width_px=diff.shape[1],height_px=diff.shape[0],max_gray_delta=int(diff.max()),
                  mean_gray_delta=float(diff.mean()),changed_pixels=int(np.count_nonzero(diff)))
    print(json.dumps(result,indent=2))
    if not result['same_undirected_paths_by_layer'] or result['reduction_pct']<50 or diff.mean()>.2:
        raise SystemExit("route acceptance failed")

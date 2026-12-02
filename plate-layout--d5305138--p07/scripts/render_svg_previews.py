"""Independent SVG rendering with Inkscape, never labeled as browser validation."""
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
if not shutil.which("inkscape"): raise SystemExit("Install Inkscape to reproduce independent SVG previews.")
results=[]
for case in ["96","384","custom","empty","unicode"]:
    source=ROOT/f"examples/output-{case}/plate.svg"; output=ROOT/f"evidence/preview-{case}-svg.png"
    argv=["inkscape",str(source),"--export-type=png","--export-width=1190",f"--export-filename={output}"]
    r=subprocess.run(argv,capture_output=True,text=True)
    results.append({"case":case,"source":str(source.relative_to(ROOT)),"preview":str(output.relative_to(ROOT)),"argv":argv,"exit":r.returncode,"stderr":r.stderr,"image_type":"Inkscape SVG render; not browser screenshot"})
    if r.returncode: raise RuntimeError(r.stderr)
    print(f"{case}: independent SVG render written")
(ROOT/"evidence/svg-render-manifest.json").write_text(json.dumps(results,indent=2)+"\n")

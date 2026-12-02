"""Optional integration check: GIMP 3 sampler vs. serialized SVG at raster pixel centers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ramp_porter as rp

GIMP_SCRIPT = """
import json, os
from pathlib import Path
from gi.repository import Gegl
src = Path(os.environ["RAMP_NATIVE_PATH"])
name = os.environ["RAMP_NATIVE_NAME"]
gradient = Gimp.Gradient.get_by_name(name)
if gradient is None:
    raise RuntimeError("GIMP did not find the staged gradient: "+name)
for var, setter in (("RAMP_FG", Gimp.context_set_foreground), ("RAMP_BG", Gimp.context_set_background)):
    if os.environ.get(var):
        assert setter(Gegl.Color.new(os.environ[var])), var
positions = [(i+0.5)/1000 for i in range(1000)]
def encode(v):
    return 12.92*v if v <= 0.0031308 else 1.055*(v**(1/2.4))-0.055
sampled = []
for c in gradient.get_custom_samples(positions, False):
    r, g, b, a = c.get_rgba()
    sampled.append([encode(r),encode(g),encode(b),a])
src.write_text(json.dumps(sampled))
"""


def check(source, keep_png=None, fg=None, bg=None):
    from PIL import Image
    name, segments = rp.parse(source.read_bytes(), source.stem, fg, bg)
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        grad_dir = temp/"config/GIMP/3.0/gradients"
        grad_dir.mkdir(parents=True)
        # Use a private resource name so GIMP cannot select an installed namesake.
        text = source.read_text(encoding="utf-8-sig").splitlines()
        if text[1].startswith("Name:"):
            text.pop(1)
        text.insert(1, "Name: Ramp Porter native test")
        (grad_dir/"native-check.ggr").write_text("\n".join(text)+"\n", encoding="utf-8")
        samples = temp/"native.json"
        env = dict(os.environ, XDG_CONFIG_HOME=str(temp/"config"),
                   XDG_CACHE_HOME=str(temp/"cache"), XDG_DATA_HOME=str(temp/"data"),
                   RAMP_FG=fg or "", RAMP_BG=bg or "", RAMP_NATIVE_PATH=str(samples), RAMP_NATIVE_NAME="Ramp Porter native test")
        script = temp/"native.py"
        script.write_text(GIMP_SCRIPT)
        subprocess.run(["gimp-console", "-nif", "--batch-interpreter=python-fu-eval",
                        "-b", f"exec(open({str(script)!r}).read())", "--quit"],
                       check=True, env=env, stdout=sys.stderr)
        native = json.loads(samples.read_text())
        bundle = temp/"svg"
        rp.export(source, bundle, 1, 4096, fg, bg)
        svg = (bundle/"gradient.svg").read_bytes()
        stops = rp.read_stops(svg)
        offsets = [x for x,c in stops]
        starts = [s.left for s in segments]
        target = temp/"render.png"
        subprocess.run(["inkscape", str(bundle/"gradient.svg"), "--export-filename="+str(target)],
                       check=True, env=env, stdout=sys.stderr)
        raster = Image.open(target).convert("RGBA")
        assert raster.size == (1000,140)
        worst = {"source_model": (0,0), "exported_stops": (0,0),
                 "inkscape_alpha_or_composite_black_or_white": (0,0)}
        for i, ref in enumerate(native):
            x = (i+0.5)/1000
            model = segments[rp.bisect_right(starts, x)-1].sample(x)
            saved = rp.svg_sample(stops, offsets, x)
            actual = [u/255 for u in raster.getpixel((i,70))]
            def visible(c):
                return [c[3]]+[v*c[3]+bg*(1-c[3]) for bg in (0,1) for v in c[:3]]
            for key, delta in zip(worst, (rp.difference(model, ref), rp.difference(saved, ref),
                                          rp.difference(visible(actual), visible(ref)))):
                if delta > worst[key][0]:
                    worst[key] = (delta, i)
        result = {"name":name, "source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                  "svg_sha256":hashlib.sha256(svg).hexdigest(), "samples":len(native), "fg":fg, "bg":bg,
                  "inkscape":subprocess.check_output(["inkscape","--version"],env=env,text=True).strip(),
                  "gimp":subprocess.check_output(["gimp-console","--version"],env=env,text=True).strip(),
                  "maximum_codes_and_pixel_columns":worst}
        if keep_png:
            shutil.copyfile(target,keep_png)
        if worst["source_model"][0] > 0.08 or worst["exported_stops"][0] > 1.08 or worst["inkscape_alpha_or_composite_black_or_white"][0] > 3:
            print(json.dumps(result,indent=2),file=sys.stderr)
            raise ValueError("native integration threshold exceeded")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--png",type=Path)
    parser.add_argument("--fg")
    parser.add_argument("--bg")
    args = parser.parse_args()
    print(json.dumps(check(args.source, args.png, args.fg, args.bg),indent=2))

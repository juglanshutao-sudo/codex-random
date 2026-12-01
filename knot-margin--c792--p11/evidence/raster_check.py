"""Optional independent print check; requires Inkscape CLI and Pillow."""
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageChops

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as scratch:
    for name, (w,h) in {"a5":(148,210),"card":(170,110)}.items():
        masks=[]
        for layer in ("border","overlay"):
            out=Path(scratch)/(layer+".png")
            subprocess.run(["inkscape",str(root/"samples"/name/(layer+".svg")),"--export-dpi=254",
                            "--export-filename="+str(out)],stderr=subprocess.DEVNULL,check=True)
            with Image.open(out) as rendered:
                assert rendered.size == (10*w,10*h), rendered.size
                masks.append(rendered.convert("RGBA").getchannel("A").point(lambda a:255 if a>12 else 0))
        overlap=ImageChops.multiply(*masks)
        count=overlap.histogram()[255]
        assert count==0, f"{name} has {count} overlapping answer/wall pixels"
        print(f"{name}: {w*10}x{h*10} px at 254 DPI; {count} overlapping wall/answer pixels")

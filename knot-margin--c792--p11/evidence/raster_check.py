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
        out=Path(scratch)/"calibration.png"
        subprocess.run(["inkscape",str(root/"samples"/name/"calibration.svg"),"--export-dpi=254",
                        "--export-filename="+str(out)],stderr=subprocess.DEVNULL,check=True)
        with Image.open(out) as rendered:
            alpha=rendered.getchannel("A")
            start_x,start_y=(w*10-200)//2,(h*10-200)//2
            # Look inside each 0.85 mm tick, clear of the long baseline.
            def centers(run):
                groups=[]
                for index,ink in enumerate(run):
                    if ink>90:
                        if groups and groups[-1][-1]==index-1:
                            groups[-1].append(index)
                        else:
                            groups.append([index])
                return [(group[0]+group[-1])/2 for group in groups]
            xs=centers([alpha.getpixel((x,start_y+4)) for x in range(start_x-3,start_x+204)])
            ys=centers([alpha.getpixel((start_x+4,y)) for y in range(start_y-3,start_y+204)])
            assert len(xs)==len(ys)==21, (xs,ys)
            assert xs[-1]-xs[0]==ys[-1]-ys[0]==200, (xs,ys)
            print(f"{name}: both 20 mm calibration rulers span 200 px, with 21 visible ticks each")

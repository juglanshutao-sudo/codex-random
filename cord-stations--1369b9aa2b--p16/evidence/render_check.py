"""从项目根运行；可选依赖 Inkscape CLI、Pillow。输出 PNG 的标记中心抽查。"""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from PIL import Image

project = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from test_svg import line


def main():
    rows = []
    color = (150,45,23,255)
    with TemporaryDirectory() as folder:
        src,svg,png = [Path(folder)/x for x in ("in.json","actual.svg","actual.png")]
        for axis in ["x","y"]:
            for scale in [Fraction(1,10**28),Fraction(1),Fraction(10**28)]:
                src.write_text(json.dumps(line(axis,scale)))
                subprocess.run([sys.executable,"-B",project/"cord.py",src,"--svg",svg],check=True,capture_output=True)
                subprocess.run(["inkscape",svg,"--export-width=780",f"--export-filename={png}"],check=True,capture_output=True)
                _,_,w,h = map(float,ET.parse(svg).getroot().get("viewBox").split())
                with Image.open(png) as raster:
                    image = raster.convert("RGBA")
                zoom = min(image.width/w,image.height/h)
                dx,dy = (image.width-w*zoom)/2,(image.height-h*zoom)/2
                marks = [(35,60),(112.5,60),(655,60)] if axis=="x" else [(35,60),(35,111.25),(35,470)]
                pixels = [(round(dx+x*zoom),round(dy+y*zoom)) for x,y in marks]
                assert all(image.getpixel(p)==color for p in pixels),(axis,scale,pixels)
                rows.append(dict(axis=axis,scale=str(scale),pixel_size=image.size,mark_centers=pixels,color=color))
    print(json.dumps(rows,indent=2))


if __name__=="__main__":
    main()

"""可选 Inkscape + Pillow 复核多种站点顺序，打印实际 PNG 像素。"""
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
from test_svg_order import two_lines,expect_line


def sample(folder, source, marks):
    src,svg,png = [folder/name for name in ("in.json","out.svg","out.png")]
    src.write_text(json.dumps(source))
    subprocess.run([sys.executable,"-B",project/"cord.py",src,"--budget","2","--svg",svg],check=True,capture_output=True)
    subprocess.run(["inkscape",svg,"--export-width=780",f"--export-filename={png}"],check=True,capture_output=True)
    _,_,w,h = map(float,ET.parse(svg).getroot().get("viewBox").split())
    with Image.open(png) as img:
        image = img.convert("RGBA")
    scale = min(image.width/w,image.height/h)
    dx,dy = (image.width-w*scale)/2,(image.height-h*scale)/2
    pixels = [(round(dx+x*scale),round(dy+y*scale)) for x,y in marks]
    colors = [image.getpixel(p) for p in pixels]
    assert all(color==(150,45,23,255) for color in colors)
    return {"raster_size":image.size,"pixels":pixels,"sampled_color":colors[0]}


def main():
    results = []
    with TemporaryDirectory() as folder:
        for axis in ("x","y"):
            for order in ([4,3,6,0,4],[0,4,1,3,6,4],[6,4,4,3,0]):
                data = two_lines(axis,order,Fraction(1,10**28) if axis=="y" else 1)
                record = sample(Path(folder),data,expect_line(axis,order)["marks"])
                results.append(dict(axis=axis,order=order,**record))
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()

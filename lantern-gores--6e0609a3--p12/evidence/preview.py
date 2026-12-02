"""Rasterize the actual demo PDF to a compact proof sheet."""
from pathlib import Path
import fitz
from PIL import Image

base=Path(__file__).resolve().parent
with fitz.open(base.parent/"demo/300mm-a4/pattern.pdf") as doc:
    tiles=[]
    for page in doc:
        raster=page.get_pixmap(matrix=fitz.Matrix(0.85,0.85),alpha=False)
        tiles.append(Image.frombytes("RGB",(raster.width,raster.height),raster.samples))
width=sum(i.width+10 for i in tiles)+10
proof=Image.new("RGB",(width,max(i.height for i in tiles)+20),"#d9e1e0")
x=10
for tile in tiles:
    proof.paste(tile,(x,10))
    x+=tile.width+10
proof.save(base/"printed-pages.png",optimize=True)

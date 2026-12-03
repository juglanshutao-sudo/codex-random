"""Render the four source-edge meanings beside the corresponding handed-off proof."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
folder = root/"evidence/compiled"
report = json.loads((folder/"proof.json").read_text())
target = next(p for p in report["proofs"] if p["size"] == [120, 56])
check = report["compiler_check"]
geom = check["geometry"]
paper, ink, quiet = "#f7f5ef", "#202824", "#58655c"
green, pink = "#14795b", "#b51a63"
canvas = Image.new("RGB", (940, 546), paper)
draw = ImageDraw.Draw(canvas)


def label(x, y, text, size=16, color=ink, anchor="la"):
    draw.text((x,y), text, font=ImageFont.load_default(size=size), fill=color, anchor=anchor)


def place(path, x, y, scale):
    with Image.open(path) as original:
        im = original.convert("RGBA")
        im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
        canvas.paste(im, (x,y), im)


label(28,17, "Reading the four marker edges", 32)
label(29,64, "Android framework   /   btn_default_normal.9.png   /   mdpi", 17, quiet)
draw.line((28,101,912,101), fill="#b9bcb2")
label(28,117, "Source   /   5x view", 20)
label(485,117, "120 x 56 px   /   3x view", 20)

place(root/"samples"/report["source"], 173,196,5)
draw.line([(237,194),(237,182),(216,182)], fill=green, width=2)
label(215,156, "Top  /  stretch X", 16, green, "ma")
draw.line([(170,262),(147,262)], fill=green, width=2)
label(138,248,"Left",16,green,"ra")
label(138,269,"stretch Y",16,green,"ra")
draw.line([(303,332),(325,332)], fill=pink, width=2)
label(334,316,"Right",16,pink)
label(334,337,"content Y",16,pink)
draw.line([(237,447),(237,461),(253,461)], fill=pink, width=2)
label(262,449, "Bottom  /  content X",16,pink)

place(folder/target["overlay"],485,184,3)
l,t,r,b = target["content_ltrb"]
label(485,368,f"Text area   {r-l} x {b-t} px",21,pink)
label(485,404, f'X stretch  {geom["stretch_x"][0]}     Y stretch  {geom["stretch_y"][0]}',16)
label(485,431, f'Padding  L / T / R / B    {geom["padding_ltrb"]}',16)
label(485,458, f'{geom["region_count"]} source regions',16)
draw.line((28,493,912,493),fill="#b9bcb2")
label(28,509,"Matched compiled npTc geometry",16,green)
label(912,509,check["version"],15,quiet,"ra")
canvas.save(root/"evidence/compiler-plate.png")

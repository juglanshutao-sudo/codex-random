"""Build the README inspection plate from the actual production input and exports."""
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
base = ROOT / "evidence/aosp"
manifest = json.loads((base/"proof.json").read_text())
canvas = Image.new("RGB", (780, 460), "#f6f4ef")
ink = "#232621"
accent = "#bd1268"
d = ImageDraw.Draw(canvas)
font = lambda size: ImageFont.load_default(size=size)
d.text((28,18), "Android button  /  content proof", font=font(28), fill=ink)
d.text((29,59), "AOSP   android-9.0.0_r1     /     drawable-mdpi     /     3x pixel view", font=font(15), fill=ink)
d.line((28,91,750,91), fill="#a09d95")

def show(filename, x, y):
    with Image.open(filename) as sample:
        rgb = sample.convert("RGBA")
        rgb = rgb.resize((rgb.width*3,rgb.height*3), Image.Resampling.NEAREST)
        canvas.paste(rgb, (x,y), rgb)

show(ROOT/"samples/btn_default_normal.9.png",28,135)
d.text((28,102), "SOURCE", font=font(15), fill=ink)
for index, x in ((0,150), (2,330)):
    item = manifest["proofs"][index]
    show(base/item["overlay"],x,135)
    d.text((x,102), item["image"][:-4] + " px", font=font(15), fill=ink)
    d.text((x,315), str(item["content_ltrb"]), font=font(16), fill=accent)
d.line((28,358,750,358), fill="#a09d95")
d.text((28,377), "Magenta traces the usable content box. Coordinates exclude its right and bottom edge.",font=font(16), fill=ink)
d.text((28,410), "Both targets retain 11 px at the left and right, 7 px above and 11 px below.",font=font(16), fill=ink)
canvas.save(ROOT/"evidence/plate.png")

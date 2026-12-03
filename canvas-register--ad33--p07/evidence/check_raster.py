"""Compare dark pixels of the actual published PNG against IIIF fragment targets."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root/"demo/manifest.json").read_text())
canvas = manifest["items"][0]
painting = canvas["items"][0]["items"][0]
offset_x, offset_y, width, height = map(int,painting["target"].split("#xywh=")[1].split(","))
display = Image.open(root/"examples/display.png").convert("RGB")
assert display.size == (width,height)
sheet = Image.new("RGB",(canvas["width"],canvas["height"]),"white")
sheet.paste(display,(offset_x,offset_y))
gray = sheet.convert("L")
ink = {(x,y) for y in range(gray.height) for x in range(gray.width) if gray.getpixel((x,y)) < 120}
annos = json.loads((root/"demo/pages"/canvas["annotations"][0]["id"].split("/")[-1]).read_text())["items"]
outlines = ImageDraw.Draw(sheet)
remaining = set(ink)
results = []
for ann in annos:
    x,y,w,h = map(int,ann["target"].split("#xywh=")[1].split(","))
    hit = {(u,v) for u,v in ink if x <= u < x+w and y <= v < y+h}
    assert hit, ann["target"]
    remaining -= hit
    ux,vy = zip(*hit)
    results.append({"text": ann["body"]["value"],"annotation_xywh":[x,y,w,h],"dark_pixels":len(hit),
                    "ink_bbox":[min(ux),min(vy),max(ux)-min(ux)+1,max(vy)-min(vy)+1]})
    outlines.rectangle((x,y,x+w-1,y+h-1),outline="#cf4054")
assert not remaining, f"{len(remaining)} dark pixels missed"
sheet.save(root/"evidence/overlay.png")
print(json.dumps({"threshold":120,"total_dark_pixels":len(ink),"outside_all_annotations":len(remaining),
                  "lines":results},indent=2))

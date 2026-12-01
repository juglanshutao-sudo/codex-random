"""Plot the published original study from its event manifest (Pillow + DejaVu)."""
import json
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
with zipfile.ZipFile(root / "examples/tide-clock.zip") as z:
    score = json.loads(z.read("events.json"))
img = Image.new("RGB", (1320, 610), "#f9f5eb")
draw = ImageDraw.Draw(img)
ink, line, dim = "#203c3a", "#dcd6c7", "#536962"
def font(name, size):
    return ImageFont.truetype(name + ".ttf", size)
title = font("DejaVuSerif", 60)
label = font("DejaVuSans", 19)
small = font("DejaVuSansMono", 14)
draw.text((42, 20), score["title"], font=title, fill=ink)
draw.text((44, 98), "FugueDeck   /   Study for three voices", fill=dim, font=label)
draw.text((1276, 83), f"{score['meter']}     {score['tempo']} BPM", anchor="ra", fill=ink,font=small)
x0,x1 = 190,1276
def xpos(t):
    return x0 + round((x1-x0)*t/score['end'])
bar = 4*score["ppq"]
for b in range(9):
    x=xpos(b*bar)
    draw.line((x,165,x,540), fill=line, width=1)
    if b<8:
        draw.text((x+5,143),f"BAR {b+1}",font=small,fill=dim)
palette = ["#006c65","#a44e32","#45677e"]
for lane,(v,color) in enumerate(zip(score["voices"],palette)):
    top = 176 + 123*lane
    keys = [n["pitch"] for n in v["notes"]]
    maxkey=max(keys)
    draw.text((42,top+32), ["Flute","Clarinet","Pizz. bass"][lane],font=label,fill=color)
    draw.text((42,top+62),f"{len(keys)} notes",font=small,fill=dim)
    for e in v["entries"]:
        a,b=xpos(e["start"]),xpos(e["end"])
        draw.line((a+2,top+108,b-2,top+108),fill=color,width=2)
    for n in v["notes"]:
        x=xpos(n["on"])
        end=xpos(n["off"])
        y=top+8+(maxkey-n["pitch"])*5
        draw.rounded_rectangle((x+1,y,max(x+2,end-2),y+5),radius=2,fill=color)
draw.line((42,548,1276,548),fill=ink,width=1)
draw.text((42,567),"Horizontal distance = time     /     Vertical step = semitone     /     Underlines = motif entries",font=small,fill=dim)
img.save(root/"evidence/tide-clock.png")

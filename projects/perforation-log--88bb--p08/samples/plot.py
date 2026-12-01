"""Draw a faithful-scale audit view of the split Duo-Art excerpt and its localized notes."""
import csv
import json
from pathlib import Path
import argparse

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent


def draw_figure(report, out):
    cfg = json.loads((ROOT/"samples/roll.json").read_text())
    with Image.open(ROOT/"samples/west.png") as left, Image.open(ROOT/"samples/east-reverse.png") as right:
        mask = Image.new("L", (571,558),255)
        mask.paste(left,(0,0))
        mask.paste(ImageOps.invert(right.convert("L")).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (260,0))
    with (report/"notes.csv").open() as f:
        notes = list(csv.DictReader(f))
    lanes = {t["label"]:t["position"] for t in cfg["tracks"]}
    image = Image.new("RGB", (780,740), "#f7f4e9")
    pen = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=13)
    pen.text((29,20), "Perforation Log", font=ImageFont.load_default(size=28), fill="#123b3d")
    pen.text((29,61), "Duo-Art 5696  /  300 dpi   ·   14 groups of physical punches",font=font, fill="#334947")
    x,y = 107,110
    colors = ImageOps.colorize(mask, "#0d3739", "#fffdf5")
    image.paste(colors,(x,y))
    for pos in (260,330):
        for offset in range(0,558,8):
            pen.line((x+pos,y+offset,x+pos,y+offset+4), fill="#d89955",width=1)
    for lane,row in lanes.items():
        pen.text((41,y+row-8), lane, font=font, fill="#234648")
    for note in notes:
        row = lanes[note["track"]]
        a,b = int(note["start_px"]),int(note["end_px"])
        pen.line((x+a,y+row+12,x+b-1,y+row+12), fill="#b53d23",width=2)
    for tick in range(0, 551, 50):
        pen.line((x+tick, y+558, x+tick,y+563),fill="#76908a")
        pen.text((x+tick-5,y+566),str(tick),font=small,fill="#47605c")
    pen.text((x+257,83), "overlap 260 to 330 px",font=small,fill="#925021")
    pen.text((29,703), "Track labels = calibrated lanes. Rust lines = measured note spans. Horizontal axis = global pixels.",
             font=small,fill="#234648")
    image.save(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("png",type=Path)
    args = parser.parse_args()
    draw_figure(args.report,args.png)

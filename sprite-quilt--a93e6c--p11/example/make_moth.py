"""Original luna silk moth. Regenerates editable PNG files in example/moth."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

DEST = Path(__file__).parent / "moth"
INK = "#244249"
SAGE = "#88ba87"
MINT = "#c9dea2"
GOLD = "#ffd28a"
TEAL = "#517e72"


def moth(pose):
    tile = Image.new("RGBA", (29,25))
    d = ImageDraw.Draw(tile)
    # Each pose uses a different wing silhouette and its own ocellus placement.
    wing, back, stripe, eye = [
        ([(1,2),(5,3),(10,5),(13,10),(12,14),(8,13),(3,9)], [(4,11),(11,11),(13,14),(9,18),(4,22),(6,16)], [(2,4),(6,5),(10,8),(12,11)], (6,8)),
        ([(3,0),(8,2),(11,5),(13,10),(12,14),(8,11),(5,7)], [(7,10),(12,12),(13,15),(10,18),(7,23),(8,16)], [(4,2),(8,4),(10,7),(12,10)],(8,7)),
        ([(7,0),(10,2),(12,6),(14,10),(13,14),(10,10),(8,6)], [(10,10),(13,12),(13,16),(11,20),(9,23),(10,17)], [(8,2),(10,4),(11,7),(13,10)],(10,7)),
    ][pose]
    d.polygon(back,fill=TEAL,outline=INK)
    d.polygon(wing,fill=SAGE,outline=INK)
    d.line(stripe,fill=MINT)
    x,y = eye
    d.rectangle((x,y,x+2,y+2), fill=INK)
    d.point((x+1,y+1),fill=GOLD)
    left = tile.crop((0,0,14,25))
    tile.paste(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(15,0))
    d.line([(13,8),(10,5),(10,3)], fill=GOLD)
    d.line([(15,8),(18,5),(18,3)], fill=GOLD)
    d.rectangle((13,9,15,15),fill=INK)
    d.rectangle((13,9,15,11),fill=GOLD)
    d.line([(14,12),(14,16)],fill=GOLD)
    d.point((14,17),fill="#b47e5e")
    return tile


timeline = [
    ("settle",0,4,6,187), ("hold",0,4,6,93), ("lift",1,8,5,67),
    ("apex",2,13,2,81), ("glide",1,18,3,112), ("turn",0,16,6,143),
    ("afterglow",None,0,0,71), ("return",1,7,6,104),
]
DEST.mkdir(exist_ok=True)
rows = []
for index,(name,pose,x,y,ms) in enumerate(timeline):
    im = Image.new("RGBA",(48,32))
    if pose is not None:
        im.paste(moth(pose),(x,y))
    filename = f"{index+1:02}-{name}.png"
    im.save(DEST / filename)
    rows.append(dict(name=name,ms=ms,file=filename))
(DEST / "quilt.json").write_text(json.dumps(dict(format="sprite-quilt/project-1",canvas=[48,32],frames=rows),indent=2) + "\n")

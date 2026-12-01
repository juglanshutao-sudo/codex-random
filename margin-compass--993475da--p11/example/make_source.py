"""Render the project's original print-shop handover sheet, then simulate a tilted scan."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAPER = (248, 246, 237)
im = Image.new("RGB", (860, 1000), PAPER)
draw = ImageDraw.Draw(im)
ink, teal = "#263733", "#1f5e59"


def text(x, y, value, size, color=ink):
    draw.text((x, y), value, font=ImageFont.load_default(size=size), fill=color)


text(65, 64, "HARBOR PRINT ROOM", 21, teal)
text(64, 115, "Press handover", 54)
draw.line((65, 208, 795, 208), fill=teal, width=3)
text(65, 228, "BENCH 04     /     THURSDAY MORNING", 18, teal)
rows = [
    ("Paper", ["Counted the cream stock before opening the tray.",
               "Six short sheets remain in the blue folder."]),
    ("Inking", ["Cleaned the roller with the cloth from the lower shelf.",
                "The first pull left a pale patch near the foot."]),
    ("Register", ["Marked the left guide before changing the packing.",
                  "The second pull aligned with the proof on the board."]),
    ("Handover", ["Leave the drying rack beside the north window.",
                  "Write the final count in the register at close."]),
]
for index, (title, lines) in enumerate(rows):
    y = 308 + index * 142
    text(65, y, title, 26, teal)
    for j, line in enumerate(lines):
        text(66, y + 44 + j * 32, line, 22)
draw.line((65, 912, 795, 912), fill="#91988e", width=1)
text(65, 931, "Station log     /     Sheet 17", 16, teal)
scan = im.rotate(3.2, Image.Resampling.BICUBIC, fillcolor=PAPER)
noise = np.random.default_rng(202).normal(0, 1.4, (im.height, im.width, 1))
shade = np.linspace(-8, 0, im.width)[None, :, None]
pixels = np.asarray(scan) + shade + noise
Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(Path(__file__).with_name("press-sheet.jpg"), quality=90)

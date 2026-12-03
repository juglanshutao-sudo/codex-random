"""Enlarge the same pixels in the two PNGs downloaded through the UI."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

project = Path(__file__).resolve().parents[1]
old = Image.open(project / "evidence/tide.png").convert("RGB")
new = Image.open(project / "evidence/v3/tide.png").convert("RGB")
assert old.size == new.size == (1350, 900)

# Origins are the same three declared in the numerical certificate.
origins = [(390, 290), (760, 410), (455, 525)]
shape = 96
zoom = 2
tile = shape * zoom
pad = 12
image = Image.new("RGB", (3 * (tile + pad) + pad, 2 * (tile + 44) + 23), "#f6f3e9")
text = ImageDraw.Draw(image)
font = ImageFont.load_default(size=15)
for row, (source, label) in enumerate([(old, "1 sample / pixel"), (new, "4 samples / pixel")]):
    top = row * (tile + 44)
    text.text((pad, top + 7), label, font=font, fill="#18382f")
    for i, (x, y) in enumerate(origins):
        left = pad + i * (tile + pad)
        crop = source.crop((x, y, x + shape, y + shape))
        image.paste(crop.resize((tile, tile), Image.Resampling.NEAREST), (left, top + 31))
        if row == 1:
            text.text((left, top + tile + 35), f"({x}, {y})  /  2x", font=font, fill="#18382f")
image.save(project / "evidence/v3/print-detail.png")

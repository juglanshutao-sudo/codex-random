"""Render controlled host-foreground pairs and count the changed glyph pixels."""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--label-font', default='NotoSansCJK-Regular.ttc',
                    help='Chinese font filename installed locally, or its path')
args = parser.parse_args()
heading = ImageFont.truetype(args.label_font, 28)
label = ImageFont.truetype(args.label_font, 18)
glyphs = ImageFont.truetype(str(ROOT / 'samples/soundings.ttf'), 140)
paper = '#FAF6EB'
canvas = Image.new('RGB', (815, 461), paper)
draw = ImageDraw.Draw(canvas)
draw.text((23, 14), '同一色板，只改变宿主前景色', font=heading, fill='#203831')
draw.text((24, 58), 'P0  ·  相同背景、字号和字库', font=label, fill='#314640')
tallies = []
for col, name in enumerate(('sound', 'shoal', 'beacon')):
    x = 170 + col * 212
    draw.text((x, 99), name, font=label, fill='#243D36')
    patches = []
    for row, foreground in enumerate(('#2B433E', '#D93338')):
        patch = Image.new('RGB', (164, 131), paper)
        ImageDraw.Draw(patch).text((6, 119), chr(0xe700 + col), font=glyphs,
                                   anchor='ls', fill=foreground, embedded_color=True)
        y = 130 + 136 * row
        canvas.paste(patch, (x, y))
        if col == 0:
            draw.text((24, y + 45), foreground, font=label, fill=foreground)
        patches.append(patch)
    delta = ImageChops.difference(*patches)
    changed = sum(pixel != (0, 0, 0) for pixel in delta.getdata())
    tallies.append(changed)
    draw.text((x, 415), f'变化 {changed} 像素', font=label, fill='#243D36')
assert tallies[0] > 0 and tallies[1] > 0 and tallies[2] == 0, tallies
canvas.save(ROOT / 'evidence/foreground-proof.png')
print('P0, same background. RGB pixels changed:', *tallies)

"""Small seeded wipe test. Rain should disappear under a traveling canopy."""
from pathlib import Path
from PIL import Image, ImageDraw


def covered(x, y, center, radius):
    return abs(x-center) < radius and y > 24


if __name__ == '__main__':
    output = Image.new('RGB', (480, 100), '#d7e1dc')
    draw = ImageDraw.Draw(output)
    for i, center in enumerate([35, 75, 115]):
        left = i * 160
        for x in range(4, 160, 9):
            for y in range(5, 100, 12):
                if not covered(x, y, center, 32):
                    draw.line((left+x-2, y, left+x, y-4), fill='#5f8090')
        draw.pieslice((left+center-32, 5, left+center+32, 43), 180, 360, fill='#a24233')
        draw.polygon([(left+72,72),(left+75,61),(left+82,67),(left+89,66),(left+83,73)], fill='#d29d3e')
    assert [covered(75,68,c,32) for c in [35,75,115]] == [False,True,False]
    output.save(Path(__file__).with_name('v0-canopy.png'))

"""Two original digital ink swatches. Regenerate with Pillow and NumPy."""
from pathlib import Path
import math
import random
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SIZE = 144


def grain(image, rng):
    rgb = np.array(image).astype(int)
    noise = np.random.default_rng(rng).normal(0, 3, (SIZE, SIZE, 1))
    return Image.fromarray(np.clip(rgb + noise, 0, 255).astype('uint8'))


def tide():
    rng = random.Random(410)
    image = Image.new('RGB', (SIZE, SIZE), '#263e42')
    draw = ImageDraw.Draw(image)
    for stripe in range(-24, 26):
        phase = rng.random() * 2
        for filament in range(rng.randint(4, 8)):
            offset = rng.uniform(-3, 3)
            points = [(x, round(.65 * x + stripe * 11 + offset
                                 + 4 * math.sin(.045*x + phase)
                                 + 1.2*math.sin(.14*x + stripe))) for x in range(-5, SIZE+5)]
            draw.line(points, fill=rng.choice(['#dca85b','#dfc18d','#638181','#6f9894','#344c51']))
    for _ in range(100):
        x, y = rng.randrange(SIZE), rng.randrange(SIZE)
        draw.line((x,y,x+2,y+1), fill='#bec4a7')
    return grain(image, 12)


def lichen():
    rng = random.Random(538)
    image = Image.new('RGB', (SIZE, SIZE), '#eed8aa')
    draw = ImageDraw.Draw(image)
    for _ in range(126):
        x, y = rng.randrange(-5,SIZE+4), rng.randrange(-5,SIZE+4)
        r = rng.uniform(1.2, 7)
        angles = [i*math.tau/13 for i in range(13)]
        radii = [r*rng.uniform(.72, 1.18) for _ in angles]
        pts = [(x+s*math.cos(a), y+.83*s*math.sin(a)) for a,s in zip(angles,radii)]
        draw.polygon(pts, fill=rng.choice(['#8e4937','#be6549','#52604d','#6b6d4d']))
        if r > 4:
            draw.arc((x-r*.6,y-r*.48,x+r*.45,y+r*.4), 165,325,fill='#d8ad78')
        for _ in range(3):
            draw.point((x+rng.randrange(-9,9), y+rng.randrange(-9,9)), fill='#9c7955')
    return grain(image, 63)


if __name__ == '__main__':
    tide().save(ROOT/'tideline.png')
    lichen().save(ROOT/'lichen.png')

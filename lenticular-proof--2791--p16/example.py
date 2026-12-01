"""Draw the four original South Shoal source plates and the digital contact sheet."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 780
PAP = "#f7edcf"
BASE = "#182b3c"
PALETTES = [
    ("#17263e", "#545b78", "#f2ce86", "#51556b", "#354458", "NIGHT WATCH"),
    ("#444668", "#c87775", "#fff1bf", "#925a64", "#634959", "FIRST LIGHT"),
    ("#dc8270", "#efc798", "#fff0c4", "#b37a73", "#925f61", "SUNRISE"),
    ("#9ab5af", "#f0d9a3", "#fff5cf", "#91a099", "#677d80", "DAY WATCH"),
]


def rgb(color):
    return bytes.fromhex(color[1:])


def interpolate(a, b, t):
    return tuple(round(v + (w - v) * t) for v, w in zip(rgb(a), rgb(b)))


def font(n):
    return ImageFont.load_default(size=n)


def plate(k):
    a, b, sun, ridge, sea, stage = PALETTES[k]
    image = Image.new("RGB", (W, H), PAP)
    d = ImageDraw.Draw(image)
    x0, x1, y0, y1 = 31, W - 32, 30, H - 31
    for y in range(y0, y1 + 1):
        d.line((x0, y, x1, y), fill=interpolate(a, b, (y - y0) / (y1 - y0)))
    # Stationary stars and a navigational arc put the changed light position in context.
    for i in range(26 - k * 6):
        x = 65 + ((i * 431 + 77) % 1034)
        y = 66 + ((i * 103 + 59) % 180)
        d.ellipse((x - 1, y - 1, x + 2, y + 2), fill=PAP)
    sx, sy = [(216, 375), (330, 305), (465, 238), (625, 184)][k]
    radius = 66
    d.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), fill=sun)
    if k < 2:
        for j in range(6):
            y = sy + j * 6 + 17
            extent = int(math.sqrt(radius ** 2 - (y - sy) ** 2))
            d.line((sx - extent, y, sx + extent, y), fill=interpolate(a, b, (y-y0)/(y1-y0)), width=2)
    d.polygon([(x0, 436), (151,400), (238,414), (338,387), (398,399), (555,354),
               (623,376), (741,332), (833,361), (961,301), (1066,339), (x1,318),
               (x1,y1), (x0,y1)], fill=ridge)
    d.rectangle((x0, 455, x1, y1), fill=sea)
    for row in range(13):
        y = 462 + row * 14
        for j in range(5):
            x = x0 + 1 + ((j * 267 + row * 39 + k * 17) % 1100)
            tail = min(x1 - 2, x + 15 + ((row * 11 + j * 37) % 95))
            d.line((x, y, tail, y), fill=interpolate(sea, PAP, .23), width=2)
    # Four deliberately thin sail positions exercise reconstruction detail loss.
    bx = 300 + k * 94
    d.polygon([(bx-35,510),(bx+28,510),(bx+20,520),(bx-23,520)], fill=BASE)
    d.polygon([(bx-2,463),(bx-2,505),(bx-31,505)], fill=PAP)
    d.line((bx,459,bx,510),fill=BASE,width=3)
    d.polygon([(x0,620),(190,601),(308,611),(492,580),(625,594),(744,551),
               (812,546),(868,514),(976,501),(1056,462),(x1,450),(x1,y1),(x0,y1)], fill=BASE)
    # A fixed beacon, lantern roof and stair rail.
    d.polygon([(852,525),(868,354),(906,354),(922,518)], fill=PAP)
    d.polygon([(864,401),(910,401),(912,422),(862,422)], fill=BASE)
    d.rectangle((864,321,910,351),fill=BASE)
    d.rectangle((871,326,879,345),fill=sun)
    d.rectangle((883,326,891,345),fill=sun)
    d.rectangle((895,326,903,345),fill=sun)
    d.polygon([(856,322),(887,296),(917,322)],fill=BASE)
    d.line((887,289,887,301),fill=BASE,width=3)
    d.line((858,353,917,353),fill=BASE,width=6)
    d.rectangle((882,470,893,511), fill=BASE)
    return image


def prepare(base):
    (base / "frames").mkdir(parents=True, exist_ok=True)
    for k in range(4):
        plate(k).save(base / "frames" / f"shoal-{k+1}.png")


def gallery(base, proof):
    canvas = Image.new("RGB", (976, 756), "#eee9db")
    d = ImageDraw.Draw(canvas)
    d.text((20, 10), "South Shoal", font=font(36), fill=BASE)
    d.text((954, 25), "FOUR VIEWS  /  DIGITAL READBACK", font=font(15), fill=BASE, anchor="ra")
    frames = []
    for k in range(4):
        with Image.open(proof / f"view-{k+1:02}.png") as view:
            canvas.paste(view.resize((463, 301), Image.Resampling.LANCZOS),
                         (16 + (k%2)*480, 68 + (k//2)*340))
            d.text((25 + (k%2)*480, 372 + (k//2)*340),
                   f"0{k+1}    {PALETTES[k][-1]}", font=font(15), fill=BASE)
            frames.append(view.resize((600,390), Image.Resampling.LANCZOS))
    canvas.save(base / "contact.png")
    frames[0].save(base / "tilt.gif", save_all=True, append_images=frames[1:]+frames[2:0:-1],
                   duration=650, loop=0, optimize=False, disposal=2)


def details(base, proof):
    """Same lantern crop in every frame. Pairs show lost detail at a fixed 3x zoom."""
    canvas = Image.new("RGB", (1040, 592), "#eee9db")
    d = ImageDraw.Draw(canvas)
    d.text((22, 14), "Lantern room", font=font(34), fill=BASE)
    d.text((22, 61), "Identical crop at 3x   /   top: source   /   bottom: reconstructed view",
           font=font(18), fill=BASE)
    for k in range(4):
        x = 18 + 256*k
        d.text((x, 105), f"VIEW {k+1:02}", font=font(16), fill=BASE)
        for y, path in [(134, base / "frames" / f"shoal-{k+1}.png"),
                        (363, proof / f"view-{k+1:02}.png")]:
            with Image.open(path) as im:
                crop = im.crop((846, 288, 926, 360))
                canvas.paste(crop.resize((240, 216), Image.Resampling.NEAREST), (x, y))
    canvas.save(base / "lantern-detail.png")


if __name__ == "__main__":
    prepare(Path(__file__).resolve().parent / "demo")

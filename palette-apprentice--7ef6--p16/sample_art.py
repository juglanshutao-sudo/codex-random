"""Original procedural pixel-art studies, no external bitmaps or palettes."""
from math import sin
from random import Random

from PIL import Image, ImageDraw


SIZE = (192, 112)
BRAND_GOLD = "#FFBF67"


def bands(draw, y0, y1, stops):
    for y in range(y0, y1):
        step = (y - y0) * len(stops) // (y1 - y0)
        draw.line((0, y, SIZE[0] - 1, y), fill=stops[step])


def tower(draw, x, y, height, reef=False):
    stone = "#283344" if not reef else "#212252"
    edge = "#526068" if not reef else "#6361AB"
    darkest = "#101826" if not reef else "#131037"
    lamp = BRAND_GOLD if not reef else "#FFA8D7"
    # Window supports, buttresses and balcony are separate shapes in the silhouette.
    draw.polygon([(x - 10, y), (x - 6, y - height), (x + 7, y - height),
                  (x + 11, y)], fill=stone)
    draw.line([(x - 6, y - height), (x - 10, y)], fill=edge, width=2)
    draw.polygon([(x + 2, y - height), (x + 7, y - height), (x + 11, y),
                  (x + 4, y)], fill=darkest)
    for row in range(y - height + 7, y - 3, 8):
        draw.line((x - 5, row, x - 3, row), fill=edge)
    draw.rectangle((x - 13, y - height - 4, x + 13, y - height - 2), fill=darkest)
    draw.rectangle((x - 7, y - height - 12, x + 7, y - height - 5), fill=lamp)
    draw.rectangle((x - 8, y - height - 12, x - 6, y - height - 5), fill=darkest)
    draw.rectangle((x - 1, y - height - 12, x + 1, y - height - 5), fill=darkest)
    draw.rectangle((x + 7, y - height - 12, x + 8, y - height - 5), fill=darkest)
    draw.polygon([(x - 12, y - height - 12), (x, y - height - 19),
                  (x + 12, y - height - 12)], fill=darkest)
    draw.line((x, y - height - 19, x, y - height - 23), fill=edge)
    draw.point((x, y - height - 24), fill=lamp)
    draw.rectangle((x - 1, y - height + 11, x + 1, y - height + 14), fill=lamp)


def shore(kind):
    rng = Random(27 if kind == "observatory" else 52)
    im = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(im)
    is_ref = kind == "observatory"
    sky = ["#172338", "#202C42", "#2B344A", "#3A3B51", "#513F51", "#664B57",
           "#805664", "#9D665E", "#C8896D", "#D79871"]
    water = ["#A47369", "#855F69", "#664E61", "#4E435C", "#3C3A53",
             "#303950", "#243548", "#1B2C40", "#152638", "#101E31"]
    bands(d, 0, 69, sky)
    for _ in range(52):
        x, y = rng.randrange(192), rng.randrange(33)
        d.point((x, y), fill=rng.choice(["#757185", "#595870", "#A1848A"]))
    moon_x = 137 if is_ref else 49
    d.ellipse((moon_x - 11, 11, moon_x + 11, 33), fill="#B28371")
    d.ellipse((moon_x - 7, 15, moon_x + 7, 29), fill="#E5AA83")
    d.line((moon_x - 8, 20, moon_x + 3, 20), fill="#CAA087")
    for y, x, length in [(29, 16, 57), (36, 102, 72), (44, 6, 68), (49, 119, 68), (56, 58, 57)]:
        d.line((x, y, x + length, y), fill=sky[min(9, y // 7 + 1)])
        d.line((x + 16, y + 1, x + length - 7, y + 1), fill=sky[min(9, y // 7 + 1)])
    d.polygon([(0, 69), (11, 59), (25, 62), (46, 44), (67, 59), (91, 54), (111, 63),
               (148, 51), (166, 55), (191, 43), (191, 70)], fill="#645266")
    d.polygon([(0, 70), (14, 65), (30, 67), (61, 57), (92, 66), (130, 61),
               (151, 67), (176, 60), (191, 65), (191, 70)], fill="#41425A")
    bands(d, 69, 112, water)
    for _ in range(135):
        y = rng.randrange(70, 111)
        x = rng.randrange(192)
        length = rng.randint(2, 18)
        pool = ["#97696A", "#9C736D", "#B28573"] if y < 77 else ["#334458", "#4C4C62", "#644F63"]
        d.line((x, y, min(191, x + length), y), fill=rng.choice(pool))

    if is_ref:
        d.polygon([(0, 83), (16, 78), (30, 72), (49, 76), (67, 83), (91, 96),
                   (119, 101), (137, 112), (0, 112)], fill="#253445")
        d.polygon([(0, 91), (19, 87), (40, 89), (58, 85), (77, 93), (107, 102),
                   (132, 112), (0, 112)], fill="#182637")
        tower(d, 42, 77, 22)
        for x, y in [(8, 80), (64, 82), (78, 91)]:
            d.line((x, y, x, y + 6), fill="#101826")
            d.point((x, y), fill=BRAND_GOLD)
    else:
        d.polygon([(192, 72), (174, 71), (164, 75), (148, 73), (132, 81), (115, 95),
                   (88, 103), (68, 112), (192, 112)], fill="#253445")
        d.polygon([(192, 91), (178, 85), (162, 88), (148, 84), (133, 92), (101, 105),
                   (91, 112), (192, 112)], fill="#182637")
        tower(d, 158, 76, 25)
        d.line((137, 77, 123, 83, 110, 83, 93, 89), fill="#101826", width=3)
        for x, y in [(126, 80), (110, 82), (95, 87)]:
            d.line((x, y, x, y + 7), fill="#101826")
            d.point((x, y - 1), fill=BRAND_GOLD)
        d.polygon([(40, 90), (69, 90), (64, 95), (47, 95)], fill="#101826")
        d.line((53, 89, 53, 77), fill="#1E2A3A", width=2)
        d.polygon([(53, 77), (63, 88), (54, 88)], fill="#AE8979")
        d.point((65, 89), fill=BRAND_GOLD)
    for y in [101, 104, 108, 111]:
        for x in range(5, 188, 3):
            dirt = y > 81 + (x / 5 if is_ref else (192 - x) / 5)
            if dirt and rng.randrange(4) == 0:
                d.line((x, y, x + rng.randrange(2, 6), y), fill="#354453")
    return im


def reef():
    rng = Random(103)
    im = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(im)
    bands(d, 0, 112, ["#AFFFF4", "#75F7F5", "#46E7EE", "#24C9E4", "#109ED1",
                      "#187ABA", "#2958A9", "#373D9D", "#443085", "#41256F"])
    for y in range(0, 95, 3):
        for _ in range(5):
            x = rng.randrange(192)
            reach = rng.randint(5, 46)
            colors = ["#BAFFF2", "#8FFFF4"] if y < 26 else ["#1AAEDA", "#5FE0E5", "#476BC2"]
            d.line((x, y, min(191, x + reach), y), fill=rng.choice(colors))
    d.polygon([(0, 0), (15, 0), (75, 63), (56, 66)], fill="#76EDEA")
    d.polygon([(36, 0), (47, 0), (103, 57), (85, 59)], fill="#94F6EB")
    for x, y in [(27, 58), (43, 64), (65, 56), (83, 74), (94, 48), (114, 60),
                 (121, 43), (128, 65), (160, 68), (179, 48)]:
        color = rng.choice(["#BDFFF0", "#EF91D7", "#5659A9"])
        d.polygon([(x - 6, y), (x - 4, y - 3), (x + 1, y - 3), (x + 5, y),
                   (x + 1, y + 2), (x - 4, y + 2)], fill=color)
        d.polygon([(x + 4, y), (x + 8, y - 3), (x + 8, y + 2)], fill=color)
    for depth, fill in [(85, "#7242AE"), (96, "#493183"), (105, "#242154")]:
        points = [(x, depth + round(6 * sin(x / 13 + depth))) for x in range(0, 193, 6)]
        d.polygon(points + [(192, 112), (0, 112)], fill=fill)
    for x in range(5, 192, 10):
        y = rng.randint(89, 112)
        length = rng.randint(6, 27)
        color = rng.choice(["#F791D5", "#F36CA6", "#B761C2", "#6253AC", "#8BD6CF"])
        for skew in [-1, 1]:
            d.line([(x, y), (x + skew * 3, y - 6), (x + 7 * skew, y - length)],
                   fill=color, width=2)
            d.point((x + 7 * skew, y - length - 1), fill="#FFC3E6")
    tower(d, 140, 106, 28, reef=True)
    for x, y in [(22, 89), (47, 90), (72, 102), (121, 100), (171, 104)]:
        d.point((x, y), fill="#EFC2EA")
    return im


def write_samples(directory):
    directory.mkdir(parents=True, exist_ok=True)
    shore("observatory").save(directory / "ember-observatory.png")
    shore("wharflight").save(directory / "wharflight.png")
    reef().save(directory / "glass-reef.png")

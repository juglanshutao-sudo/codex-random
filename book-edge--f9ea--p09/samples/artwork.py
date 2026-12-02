"""Draw the two original Tidal Station linocut studies in normalized coordinates."""
from pathlib import Path
from PIL import Image, ImageDraw
import math
import random

HERE = Path(__file__).parent


def closed():
    w, h = 640, 128
    im = Image.new("RGB", (w, h), "#b87938")
    pen = ImageDraw.Draw(im)
    for y in range(h):
        for x in range(w):
            stripe = (x / 67 + y / 86 + 0.16 * math.sin(x / 30 - y / 28)) % 1
            if stripe < 0.075 or 0.36 < stripe < 0.40:
                pen.point((x, y), "#724b2d")
            elif 0.49 < stripe < 0.81:
                pen.point((x, y), "#efd099")
    for x in range(-5, w + 33, 64):
        pen.arc((x-20, 13, x+42, 126), 205, 345, "#f6dfa9", width=3)
    return im


def revealed():
    w, h = 640, 344
    im = Image.new("RGB", (w, h), "#efc697")
    p = ImageDraw.Draw(im)
    p.ellipse((74, 59, 173, 158), fill="#e46946")
    # Distant ridges leave open sky above the warning light.
    p.polygon([(0,204),(55,171),(75,176),(120,145),(146,155),(215,115),
               (226,117),(256,93),(278,107),(309,87),(342,115),(361,110),
               (426,151),(480,125),(532,141),(582,99),(640,125),(640,h),(0,h)],fill="#bd9b7d")
    p.polygon([(0,223),(72,208),(162,212),(225,187),(275,192),(335,167),
               (374,176),(428,149),(479,165),(523,143),(559,157),(627,137),
               (640,144),(640,h),(0,h)],fill="#52847c")
    p.polygon([(0,220),(75,217),(145,226),(207,222),(275,226),(340,217),(640,220),
               (640,h),(0,h)],fill="#2b6568")
    rng = random.Random(702)
    for i in range(120):
        x,y=rng.randrange(w),rng.randrange(226,h)
        length=rng.randint(6,42)*((y-220)/135+0.25)
        p.line([(x,y),(x+length,y-1)], fill=rng.choice(["#65978b","#a5b397","#215558"]),width=2)
    dark="#243d3d"
    p.polygon([(0,293),(19,290),(39,297),(58,308),(84,310),(81,313),(121,326),
               (165,329),(193,338),(239,344),(0,h)],fill=dark)
    p.polygon([(640,194),(613,201),(599,197),(571,207),(548,203),(523,210),
               (493,216),(451,219),(438,228),(405,230),(391,240),(353,248),
               (390,251),(422,249),(403,255),(461,256),(465,262),(508,258),
               (555,265),(611,265),(640,270)],fill=dark)
    # Beacon and its keeper's roof. All paths and framing are original.
    p.polygon([(472,209),(480,111),(497,111),(508,210)],fill="#f8dfaa")
    p.polygon([(493,111),(497,111),(508,210),(498,211)],fill="#b79172")
    p.polygon([(478,139),(499,139),(502,158),(477,158)],fill="#bd4d37")
    p.polygon([(475,111),(501,111),(502,115),(474,115)],fill=dark)
    p.rectangle((480,94,497,110),fill="#edd28b",outline=dark,width=2)
    p.line((488,95,488,109),fill=dark,width=2)
    p.polygon([(475,94),(487,84),(499,91),(502,94)],fill=dark)
    p.line((487,84,487,79),fill=dark,width=2)
    p.rectangle((484,190,491,210),fill=dark)
    p.polygon([(510,192),(527,181),(543,194),(543,211),(510,212)],fill="#e2b481")
    p.polygon([(507,193),(526,178),(547,193),(541,195),(527,185),(513,196)],fill="#9b4636")
    for x,y in [(304,62),(337,47),(325,71)]:
        p.line([(x-6,y-3),(x,y),(x+5,y-4)],fill=dark,width=2)
    return im


if __name__ == "__main__":
    closed().save(HERE / "gilt.ppm")
    revealed().save(HERE / "beacon.ppm")

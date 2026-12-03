"""Three original cuts of the same tidal station, drawn on a shared horizon."""
from math import sin
import random
from PIL import Image, ImageDraw

W, H = 1320, 330
PALETTES = (
    ("#f3dca6", "#cfb980", "#739782", "#a87647", "#66563f", "#373e35", "#da602d"),
    ("#d9e6d7", "#a7c8bd", "#508988", "#346867", "#274e4d", "#193f42", "#c84b32"),
    ("#182c40", "#2d4357", "#365565", "#3c6571", "#203849", "#132b38", "#ed9d58"),
)


def scene(which):
    sky, mist, water, sand, hill, ink, signal = PALETTES[which]
    img = Image.new("RGB", (W, H), sky)
    d = ImageDraw.Draw(img)
    rng = random.Random(163 + which)
    light = ["#fcf1c7", "#fff0cd", "#eddb9d"][which]
    if which == 2:
        for _ in range(108):
            x, y = rng.randrange(W), rng.randrange(4, 148)
            r = rng.choice((1, 1, 2))
            d.ellipse((x-r, y-r, x+r, y+r), fill=mist if r == 1 else light)
        d.ellipse((238, 27, 315, 104), fill=light)
        d.ellipse((223, 17, 298, 92), fill=sky)
    else:
        sx, sy, r = ((285, 91, 49), (750, 69, 35))[which]
        d.ellipse((sx-r, sy-r, sx+r, sy+r), fill=light)
        for x, y, length in [(85,48,118),(320,72,174),(585,42,84),(728,96,145),(10,122,138)]:
            d.line((x,y,x+length,y), fill=mist, width=2)
            d.line((x+28,y+5,x+length+23,y+5), fill=mist, width=1)

    ridge = [(0,152),(65,148),(114,132),(168,139),(246,145),(321,126),
             (377,119),(408,124),(461,109),(506,117),(595,149),(660,147),
             (719,131),(778,134),(858,151),(930,131),(980,142),(1073,120),
             (1159,123),(1214,109),(1320,124)]
    d.polygon(ridge+[(W,173),(0,173)],fill=mist)
    d.rectangle((0,161,W,H),fill=water)

    if which == 2:
        # A long lamp beam, printed in two flat inks.
        d.polygon([(986,75),(301,134),(112,115)],fill="#3b5360")
        d.polygon([(986,75),(339,126),(308,121)],fill="#587171")
    # Fixed station and low basalt skerries are landmarks in all three impressions.
    d.polygon([(840,170),(895,163),(914,151),(951,149),(969,138),
               (1003,137),(1027,144),(1066,147),(1088,158),(1153,170)],fill=hill)
    d.polygon([(970,139),(976,84),(991,84),(998,139)],fill=light)
    d.polygon([(974,108),(994,108),(995,119),(972,119)],fill=signal)
    d.rectangle((975,76,992,84),fill=ink)
    d.rectangle((979,74,989,81),fill=light)
    d.polygon([(972,75),(983,64),(995,75)],fill=signal)
    d.line((983,64,983,59),fill=ink,width=2)
    d.rectangle((996,127,1024,140),fill=light)
    d.polygon([(992,127),(1009,117),(1027,127)],fill=signal)
    d.rectangle((1005,131,1010,139),fill=ink)
    d.line((904,160,950,154,979,146), fill=mist,width=2)
    for i in range(93):
        y = rng.randint(174,325)
        x = rng.randint(-10,W)
        length = rng.randint(10,71) * (y-115)/130
        d.line((x,y,x+length,y),fill=mist if i%4==0 else sand,width=1 if i%3 else 2)

    if which == 0:
        # A retreating creek curls around the exposed mussel beds.
        d.polygon([(0,183),(203,183),(422,196),(729,199),(844,209),
                   (558,217),(362,239),(197,250),(0,245)],fill=sand)
        d.polygon([(0,258),(222,269),(459,238),(653,224),(948,220),
                   (1138,240),(994,245),(761,240),(613,251),(411,291),
                   (305,330),(0,330)],fill=hill)
        for i in range(205):
            x, y = rng.randrange(W), rng.randrange(188,330)
            if img.getpixel((x,y)) not in (tuple(bytes.fromhex(sand[1:])),tuple(bytes.fromhex(hill[1:]))):
                continue
            d.line((x,y,x+rng.randrange(4,21),y-1),fill="#c1a16b",width=2)
        def wader(x, y, scale):
            def coords(points):
                return [(x+a*scale,y+b*scale) for a,b in points]
            d.polygon(coords([(-28,-8),(-10,-14),(5,-12),(12,-22),(22,-25),(27,-23),
                              (41,-24),(28,-20),(22,-19),(15,-5),(3,0),(-10,0)]),fill=ink)
            for leg in [[(-2,-2),(-2,10),(-6,19)],[(4,-2),(8,8),(18,11)]]:
                d.line(coords(leg),fill=ink,width=2)
        wader(292,237,1.18); wader(389,216,.68); wader(555,211,.47)
        for x,y,h in ((105,210,43),(142,208,37),(181,209,33),(220,208,28)):
            d.line((x,y,x+3,y-h),fill=ink,width=4)
        d.line((108,172,145,180,184,182,223,185),fill=ink,width=2)
    elif which == 1:
        # An ochre-sparred lugger on the crossing.
        d.polygon([(314,224),(345,230),(459,230),(483,221),(464,240),(349,242)],fill=ink)
        d.line((398,229,395,76),fill=ink,width=4)
        d.polygon([(388,93),(388,209),(315,214),(332,175)],fill="#c65a3f")
        d.polygon([(402,112),(454,205),(406,211)],fill=light)
        d.line((396,85,475,225),fill=ink,width=2)
        d.line((396,81,324,219),fill=ink,width=2)
        for x,y,l in ((345,248,108),(367,254,94),(337,262,49),(387,271,46),(367,282,27)):
            d.line((x,y,x+l,y),fill=sand,width=3)
        for x,y in ((573,70),(610,61),(646,75),(694,56)):
            d.line((x-9,y-3,x,y+2,x+9,y-3),fill=ink,width=2)
    else:
        # Signal light breaks into progressively shorter strokes in the swell.
        for i in range(34):
            y=180+i*4
            xc=986 + int(18*sin(i*.7))
            length = rng.randint(12,73)*(1-i/55)
            d.line((xc-length,y,xc+length,y),fill=light if i%4==0 else "#a58867",width=2)
        d.ellipse((977,71,991,83),fill=light)
        for x,y,s in ((115,222,1.2),(215,199,.72),(291,189,.54)):
            pts=[(x-15*s,y),(x-10*s,y-4*s),(x+10*s,y-4*s),(x+16*s,y)]
            d.polygon(pts,fill=ink)
            d.line((x,y,x+2*s,y-30*s),fill=ink,width=max(1,round(3*s)))
            d.ellipse((x-1*s,y-32*s,x+5*s,y-28*s),fill=signal)
    # Dry-cut waterline accents across the base.
    for i in range(14):
        x = 42 + i*96
        y=312+int(7*sin(i*1.8))
        d.line((x,y,x+23,y-1,x+37,y),fill=mist,width=1)
    return img

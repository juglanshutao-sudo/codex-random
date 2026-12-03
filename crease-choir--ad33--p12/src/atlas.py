"""Pen-and-ink map of a fictional reach. All paths are drawn here."""
import math
import random

INK = "#293e39"
SEA = "#6a9e98"
BANK = "#ede4c8"
ROUTE = "#aa4327"


def path(d, fill="none", stroke=INK, width=1, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def poly(points):
    return "M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in points)


def river(x):
    return 111 - 34*math.sin((x+34)/100) + 17*math.sin(x/57)


def width(x):
    return 22 + 7*math.sin(x/111) + 4*math.cos(x/35)


def land():
    rng=random.Random(909)
    xs=range(-10,912,5)
    result=[f'<rect width="900" height="230" fill="{BANK}"/>']
    # Engraved relief: nested contours on both banks.
    for sign in (-1,1):
        for band in range(13):
            pts=[(x,river(x)+sign*(width(x)+4+band*5.1)+
                  1.4*band*math.sin(x/82+band*.08)+.35*band*math.sin(x/18)) for x in xs]
            result.append(path(poly(pts),stroke="#a89e7a",width=.7,extra='opacity=".66"'))
    upper=[(x,river(x)-width(x)) for x in xs]
    lower=[(x,river(x)+width(x)) for x in reversed(xs)]
    result.append(path(poly(upper+lower)+"Z",SEA,INK,1.45))
    for strip in range(22):
        k=rng.uniform(-.86,.86)
        for _ in range(8):
            start=rng.randint(0,893)
            end=start+rng.randrange(6,32)
            pts=[(x,river(x)+k*width(x)+.5*math.sin(x/8)) for x in range(start,end,3)]
            result.append(path(poly(pts),stroke="#dce5ce",width=.65))
    # Tufts, field furrows and woodland hatching on dry ground.
    for _ in range(270):
        x=rng.randrange(3,899)
        y=rng.randrange(4,229)
        if abs(y-river(x))<width(x)+10: continue
        if 45<x<110 or 485<x<555 or 700<x<755:
            d=f"M{x},{y}l-2,-3m2,3l1,-5m-1,5l4,-2"
        else:
            d=f"M{x},{y}l4,-1"
        result.append(path(d,stroke="#80896c",width=.8))
    # Settlement in the lee of the northern slope.
    for x,y in [(726,30),(742,27),(759,38),(777,33),(865,33),(880,40),(854,18)]:
        result.append(path(f"M{x},{y}l8,-3l4,7l-8,3z",fill="#b4aa8b",width=.9))
    return "".join(result)


def tree(x,y):
    return path(f"M{x},{y}v-21m0,4l-7,-7m7,8l7,-10",width=2.2)+path(f"M{x-12},{y-12}q-9,-21 8,-22q16,-6 20,15l-4,-3l1,12l-5,-12l-1,12l-4,-16l-2,10l-4,-6z",fill="#9aab80",width=1.4)


def zone(i,b):
    # Shared join points at x=300, y=153 and x=600, y=52.
    data=(
        (("M0,166 Q45,170 84,141 L111,131 Q183,141 224,136 T260,153 H300",99,135),
         ("M0,166 Q48,182 104,178 Q164,171 197,151 T260,153 H300",103,177)),
        (("M300,153 H340 Q360,174 400,184 L426,190 L450,131 Q498,117 544,82 T560,52 H600",438,161),
         ("M300,153 H340 Q353,166 366,175 Q409,204 449,193 Q474,145 490,123 Q537,91 560,52 H600",469,156)),
        (("M600,52 H640 Q658,32 713,43 Q748,52 787,47 T830,43",736,47),
         ("M600,52 H640 Q657,27 675,30 Q719,22 746,42 T830,43",711,31)))
    d,x,y=data[i][b]
    art=path(d,stroke="#f8ecd2",width=6)+path(d,stroke=ROUTE,width=2.7,extra='stroke-dasharray="6 3" data-route="true"')
    if i==0 and b==0:
        for t in range(6):
            art+=path(f"M{x+t*3},{y-t*2}l-7,-10l3,-2l7,10",fill="#ebe0c2",width=1.2)
    if i==0 and b==1:
        for t in range(12):
            xx=x-18+t*3
            yy=y-7+3*math.sin(t)
            art+=path(f"M{xx:.1f},{yy:.1f}q0,-9 -4,-17m4,17q0,-11 2,-22",width=1.2)
    if i==1 and b==0:
        art+=path("M421,188L446,129l9,4l-24,59Z",fill="#d9c89d",width=2)
        for t in range(13):
            art+=path(f"M{422+t*1.86:.1f},{186-t*4.42:.1f}l8,3",width=1.3)
    if i==1 and b==1:
        art+=tree(448,193)
        art+=path("M455,165Q466,150 483,150Q476,164 455,165Z",fill="#fff2ce",width=2)
        art+=path("M460,162l19,-10m-13,1l8,13",width=1.4)
    if i==2 and b==0:
        for t in range(6):
            art+=path(f"M{x+t*5},{y-t}l-2,-7",width=2)
        art+=path("M755,46l1,-11l4,-2l2,11z",fill="#fff9e0",width=1.3)
    if i==2 and b==1:
        art+=path("M686,40l1,-20m43,22l2,-21m-46,3q21,11 45,1q-8,25 -44,7z",fill="#bdc4a2",width=1.6)
        for t in range(8):
            art+=path(f"M{690+5*t},{27+2*math.sin(t/3):.1f}l3,8m0,-7l-3,7",width=.8)
    if i==2:
        art+=path("M821,43v-12l9,-8l11,8v13zm0,-12l9,-8l12,9m-15,11v-8h5v8",fill="#ddc99d",width=1.7)
    return art

def route_joins():
    """Pair of flared mooring stations; a flat centre survives horizontal drift."""
    stamps=[]
    for number,(x,y) in enumerate(((300,153),(600,52)),1):
        shoulder=f"M{x-40},{y}h80"
        court=(f"M{x-29},{y}l10,-5l4,-12h30l4,12l10,5l-10,5l-4,12h-30l-4,-12Z")
        stamps.extend((path(shoulder,stroke="#f7eccf",width=6),
                       path(shoulder,stroke=ROUTE,width=2.7),
                       path(court,fill=ROUTE,stroke=ROUTE,width=.5)))
        # The one- and two-post signatures sit above the ink route.
        for dx in ((0,) if number==1 else (-5,5)):
            stamps.append(path(f"M{x+dx},{y-19}v-5m-2,-1h4",stroke=INK,width=2))
    return "".join(stamps)

"""Original drawn acetate slides. Coordinates below are stage units, y upward."""
import math
import random
import numpy as np
from PIL import Image, ImageDraw

SIZE = 900
INK = "#162d3a"
CREAM = "#f6deb3"
SAFFRON = "#ffbb46"
RED = "#ef543e"

class Slide:
    def __init__(self, background=None, shift=(0, 0)):
        self.im = Image.new("RGBA", (SIZE, SIZE), background or (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.shift = shift

    def pt(self, x, y):
        return (round((x+self.shift[0]+1.6)*SIZE/3.2), round((1.6-y-self.shift[1])*SIZE/3.2))

    def poly(self, coords, fill):
        self.d.polygon([self.pt(x,y) for x,y in coords],fill=fill)

    def line(self, coords, fill, w=.012):
        self.d.line([self.pt(x,y) for x,y in coords], fill=fill,width=max(1,round(w*SIZE/3.2)),joint="curve")

    def circle(self, x, y, r, fill):
        self.d.ellipse([self.pt(x-r,y+r),self.pt(x+r,y-r)],fill=fill)

def scenery(seed, offsets):
    rng = random.Random(seed)
    back = Slide("#103a4d")
    # Crescent channel, low banks, and an intaglio of horizontal wave strokes.
    back.poly([(-1.6,-1.6),(-1.6,.09),(-.8,.12),(-.35,.02),(.08,.1),(.7,.03),(1.6,.18),(1.6,-1.6)],"#427a83")
    back.poly([(-1.6,-1.6),(-1.6,-.12),(-.95,-.05),(-.65,-.10),(-.05,-.09),(.36,-.22),(.86,-.16),(1.6,-.31),(1.6,-1.6)],"#204f63")
    for i in range(350):
        x, y = rng.uniform(-1.2,1.2), rng.uniform(-.63,.10)
        dx = rng.uniform(.018,.095)
        back.line([(x,y),(x+dx*.4,y+.003),(x+dx,y)],rng.choice(["#53928e","#69978c","#2a5e69"]),.005)
    for i in range(90):
        x,y = rng.uniform(-1,1),rng.uniform(.16,1.17)
        back.circle(x,y,rng.choice([.004,.006,.008]),rng.choice(["#8bafa0","#d7c6a0"]))
    # A ridge of hand-cut ochre stepping stones at the foot of the backdrop.
    back.poly([(-1.3,-.55),(-.64,-.38),(-.42,-.42),(-.26,-.43),(-.03,-.53),(.29,-.46),(.56,-.55),(.74,-.46),(1.2,-.64),(1.3,-1.4),(-1.3,-1.4)],"#c58950")
    for i in range(90):
        x,y=rng.uniform(-1,1),rng.uniform(-.69,-.51)
        back.line([(x,y),(x+.024,y+.024)],"#926447",.006)
    lamp = Slide(shift=offsets["lantern"])
    lamp.circle(0,0,.234,RED)
    lamp.circle(0,0,.173,SAFFRON)
    lamp.circle(-.043,.025,.113,RED)
    for j in range(28):
        a = j*math.tau/28
        lamp.line([(.21*math.cos(a),.21*math.sin(a)),(.23*math.cos(a),.23*math.sin(a))],"#873f3f",.005)
    bird = Slide(shift=offsets["heron"])
    for leg in [[(-.15,.03),(-.19,-.16),(-.19,-.28),(-.26,-.29)],[(-.08,.04),(-.05,-.14),(-.10,-.24),(-.16,-.25)]]:
        bird.line(leg,SAFFRON,.014)
    bird.poly([(-.53,.10),(-.36,.15),(-.20,.23),(-.05,.24),(.045,.18),(.040,.26),(-.052,.39),(-.047,.47),(.02,.54),(.13,.51),(.16,.46),(.095,.43),(.047,.46),(.025,.42),(.11,.29),(.15,.19),(.10,.10),(-.02,.05),(-.17,.025),(-.31,.067)],CREAM)
    bird.poly([(.104,.48),(.35,.417),(.123,.43)],SAFFRON)
    bird.line([(.135,.45),(.335,.42)],"#985443",.006)
    bird.circle(.088,.481,.016,INK)
    bird.poly([(-.48,.105),(-.21,.20),(-.045,.185),(-.12,.126),(-.29,.09)],"#7ca7a3")
    for k in range(5):
        bird.line([(-.38+.04*k,.106+.006*k),(-.19+.025*k,.161+.008*k)],INK,.005)
    bird.line([(-.030,.50),(-.15,.54),(-.18,.52)],CREAM,.011)
    bird.line([(-.01,.495),(-.135,.508),(-.175,.487)],"#97b2a5",.009)
    reeds = Slide(shift=offsets["sedges"])
    for j in range(12):
        x=-.28+j*.05
        h=rng.uniform(.11,.34); slant=rng.uniform(-.11,.11)
        reeds.poly([(x,-.18),(x+slant*.25,-.13+h*.52),(x+slant,h-.18),(x+.014,-.12)],rng.choice(["#dfa750","#b57242","#dd7951"]))
        if j%3==0:
            reeds.line([(x,-.18),(x+slant,h-.16)],"#f6bb72",.005)
    return {0:np.asarray(back.im),1:np.asarray(bird.im),2:np.asarray(lamp.im),3:np.asarray(reeds.im)}

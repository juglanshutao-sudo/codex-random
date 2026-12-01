"""Growth rules for three imaginary littoral plants. Coordinates are local to the specimen."""
from dataclasses import dataclass
import hashlib
import math
from random import Random

FAMILIES = {
    "lace": ("Tide lace", "潮汐蕾蕨", "Paired pinnae divide into alternating, sickle-shaped blades."),
    "sail": ("Salt sail", "盐帆草", "More light passes through the broad, folded laminae."),
    "lantern": ("Brine lantern", "盐沼灯枝", "Forked pedicels carry inflated, ribbed seed vessels."),
}


def stream(*keys):
    # Length prefixes keep the stream identity unambiguous, even for Unicode labels.
    h = hashlib.sha256()
    for key in keys:
        part = str(key).encode()
        h.update(len(part).to_bytes(4, "big"))
        h.update(part)
    return Random(int.from_bytes(h.digest(), "big"))


def point(origin, angle, length, side=0):
    a = math.radians(angle)
    return (origin[0]+length*math.cos(a)-side*math.sin(a),
            origin[1]+length*math.sin(a)+side*math.cos(a))


def curved(origin, angle, length, bend, t):
    return point(origin, angle, length*t, bend*t*t)


def coord(p):
    return "%.2f,%.2f" % p


@dataclass
class Mark:
    role: str
    d: str
    opacity: float
    width: float
    points: list


class Plant:
    def __init__(self):
        self.marks = []

    def mark(self, role, commands, opacity, width=0):
        points = [p for cmd, coords in commands for p in coords]
        d = " ".join(cmd+" "+" ".join(map(coord,coords)) for cmd,coords in commands)
        self.marks.append(Mark(role,d,opacity,width,points))

    def stem(self, p, angle, length, bend, width, opacity=.88):
        self.mark("stem",[("M",[p]),("Q",[point(p,angle,.5*length),curved(p,angle,length,bend,1)])],
                  opacity,width)

    def blade(self, p, angle, length, half, bow, opacity, ribs=False):
        def q(t, y=0):
            return point(p,angle,length*t,bow*t*t+y)
        self.mark("blade",[("M",[p]),("C",[q(.21,half*.32),q(.43,half*1.72),q(1)]),
                           ("C",[q(.67,-half*.82),q(.33,-half*1.10),p]),("Z",[])],opacity)
        if ribs:
            self.mark("rib",[("M",[q(.04)]),("Q",[q(.44,-half*.16),q(.90)])],.51,1.25)
            for t in (.25,.40,.55):
                self.mark("rib",[("M",[q(t)]),("Q",[q(t+.10,half*.30),q(t+.18,half*.46)])],.25,.8)

    def vessel(self, p, angle, length, half, opacity):
        def q(t, side=0):
            return point(p,angle,length*t,side*half)
        self.mark("vessel",[("M",[p]),("C",[q(.14,.35),q(.2,1.10),q(.46,1)]),
                            ("Q",[q(.76,.96),q(1.07,.10)]),
                            ("Q",[q(.80,-.95),q(.50,-1)]),
                            ("C",[q(.22,-1.05),q(.20,-.30),p]),("Z",[])],opacity)
        for side in (-1,0,1):
            self.mark("rib",[("M",[q(.04)]),("Q",[q(.56,side*.78),q(1.02,.1)])],.49,1.25)

    def bounds(self):
        xs = [x for m in self.marks for x,y in m.points]
        ys = [y for m in self.marks for x,y in m.points]
        return min(xs)-3,min(ys)-3,max(xs)+3,max(ys)+3


def grow(seed, plate, family):
    form=stream("structure",seed,plate,family)
    plant=Plant()
    # Axes share one crown. Taller and shorter shoots are paired off-center.
    spread=form.uniform(21,43)
    offsets=[-spread,form.uniform(-7,8),spread*form.uniform(.68,1.18)]
    if family=="sail":
        offsets=offsets[::2] if form.random()<.45 else offsets
    for j,offset in enumerate(offsets):
        r=stream("axis",seed,plate,family,j)
        p=(r.uniform(-10,10),r.uniform(-5,6))
        angle=-90+offset+form.uniform(-8,8)
        length=r.uniform(285,385) if abs(offset)>12 else r.uniform(395,510)
        bend=r.uniform(-80,80)
        plant.stem(p,angle,length,bend,2.8 if family=="lace" else 3.8)
        count={"lace":r.randint(8,12),"sail":r.randint(5,8),"lantern":r.randint(5,8)}[family]
        for k in range(count):
            r2=stream("node",seed,plate,family,j,k)
            t=.18+.79*k/count
            origin=curved(p,angle,length,bend,t)
            heading=angle+math.degrees(math.atan2(2*t*bend,length))
            size=length*(.14+.12*math.sin(math.pi*t))*(1-.54*t)
            if family=="lace":
                for side in (-1,1):
                    branch=heading+side*r2.uniform(43,66)
                    dist=size*r2.uniform(.69,1.06)
                    curve=-side*r2.uniform(.06,.22)*dist
                    plant.stem(origin,branch,dist,curve,1.55,.81)
                    for n in range(7):
                        loc=curved(origin,branch,dist,curve,.12+.11*n)
                        for s in (-1,1):
                            span=dist*(.22+.12*math.sin(math.pi*n/7))*(1-.59*n/7)
                            plant.blade(loc,branch+s*r2.uniform(29,54),span,span*.13,-s*span*.16,r2.uniform(.46,.85))
                    plant.blade(curved(origin,branch,dist,curve,.87),branch,dist*.23,dist*.025,curve*.10,.72)
            elif family=="sail":
                side=(-1)**k
                leaf=heading+side*r2.uniform(40,72)
                pet=size*r2.uniform(.15,.31)
                plant.stem(origin,leaf,pet,-side*2,1.75)
                span=size*r2.uniform(.86,1.30)
                plant.blade(curved(origin,leaf,pet,-side*2,1),leaf,span,
                            span*r2.uniform(.18,.29),side*span*r2.uniform(-.1,.31),r2.uniform(.35,.73),True)
            else:
                side=(-1)**k
                b=heading+side*r2.uniform(40,77)
                dist=size*r2.uniform(.56,.87)
                plant.stem(origin,b,dist,side*11,1.9)
                for n in range(r2.randint(2,3)):
                    at=curved(origin,b,dist,side*11,.48+.23*n)
                    arm=b+(-1)**n*r2.uniform(22,54)
                    leg=dist*r2.uniform(.26,.46)
                    plant.stem(at,arm,leg,3,1.45)
                    base=curved(at,arm,leg,3,1)
                    span=r2.uniform(17,33)*(1.2-t*.29)
                    plant.vessel(base,arm+r2.uniform(-15,19),span,span*r2.uniform(.18,.31),r2.uniform(.40,.73))
                if k<3:
                    plant.blade(origin,heading-side*48,size*.65,size*.065,-side*3,.57)
        tip=curved(p,angle,length,bend,1)
        heading=angle+math.degrees(math.atan2(2*bend,length))
        if family=="lantern":
            plant.vessel(tip,heading,24,6,.60)
        else:
            plant.blade(tip,heading,27 if family=="lace" else 53,3 if family=="lace" else 11,3,.67,family=="sail")
    return plant

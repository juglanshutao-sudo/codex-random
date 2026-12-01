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
        # Rounded cut at the base, broad mid-stipe and a taper at the growing end.
        # The two sides follow the normal to the curved centerline.
        sides=[]
        for side in (1,-1):
            pts=[]
            for i in range(13):
                t=i/12
                center=curved(p,angle,length,bend,t)
                tangent=angle+math.degrees(math.atan2(2*bend*t,length))
                half=width*.5*(1-.67*t)*side
                pts.append(point(center,tangent,0,half))
            sides.append(pts)
        outline=sides[0]+sides[1][::-1]
        self.mark("stem",[("M",[outline[0]]),("L",outline[1:]),("Z",[])],opacity)

    def blade(self, p, angle, length, half, bow, opacity, ribs=False):
        def q(t, y=0):
            return point(p,angle,length*t,bow*t*t+y)
        self.mark("blade",[("M",[p]),("C",[q(.21,half*.32),q(.43,half*1.72),q(1)]),
                           ("C",[q(.67,-half*.82),q(.33,-half*1.10),p]),("Z",[])],opacity)
        if ribs:
            self.mark("rib",[("M",[q(.04)]),("Q",[q(.44,-half*.16),q(.90)])],.51,1.25)
            for side in (-1,1):
                for t in (.18,.31,.44,.57):
                    reach=half*(.50+.16*math.sin(t*math.pi))*(1-t*.6)*side
                    self.mark("rib",[("M",[q(t)]),
                              ("Q",[q(t+.12,reach*.30),q(t+.20,reach)])],.28,.85)

    def crozier(self, base, angle, size, sign):
        # Young frond: a curved stipe rolls into one and a half turns.
        start=point(base,angle,size*.65)
        self.stem(base,angle,size*.65,0,2.4)
        points=[start]
        for n in range(1,39):
            t=n/38
            a=angle+sign*t*500
            points.append(point(points[-1],a,size*(1.4-t)/25))
        self.mark("stem",[("M",[points[0]]),("L",points[1:])],.88,2.3)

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
    # The order and angle of attachment are intrinsic to each family.
    sign=form.choice([-1,1])
    trunk_angle=-90+sign*form.uniform(-10,10)
    height=form.uniform(375,475)
    sweep=sign*height*form.uniform(.25,.43)
    crown=(0,0)
    axes=[(crown,trunk_angle,height,sweep)]
    if family=="lace":
        axes.append((curved(crown,trunk_angle,height,sweep,.10),
                    trunk_angle-sign*form.uniform(23,36),height*form.uniform(.50,.68),
                    -sign*height*form.uniform(.19,.30)))
    elif family=="sail":
        axes.append((curved(crown,trunk_angle,height,sweep,.27),
                    trunk_angle-sign*form.uniform(29,52),height*form.uniform(.44,.66),
                    -sign*height*form.uniform(.04,.20)))
    else:
        for t,direction,ratio in [(.25,-sign,.54),(.52,sign,.34)]:
            axes.append((curved(crown,trunk_angle,height,sweep,t),
                        trunk_angle+direction*form.uniform(40,59),height*ratio,
                        -direction*height*form.uniform(.10,.20)))
    if family=="lace":
        plant.crozier(curved(crown,trunk_angle,height,sweep,.055),
                      trunk_angle+sign*29,height*.13,-sign)
    for j,(p,angle,length,bend) in enumerate(axes):
        r=stream("axis",seed,plate,family,j)
        plant.stem(p,angle,length,bend,2.8 if family=="lace" else 3.8)
        count={"lace":r.randint(9,12),"sail":r.randint(5,8),"lantern":r.randint(4,6)}[family]
        if j:
            count=max(3,round(count*.68))
        for k in range(count):
            r2=stream("node",seed,plate,family,j,k)
            # The final organs crowd the tip and diminish as the stipe narrows.
            t=.19+.76*(1-(1-k/max(1,count-1))**1.18)
            if family=="sail":
                # Broad basal leaves get more space; the opposing axes may overlap.
                t=.18+.79*k/count
            origin=curved(p,angle,length,bend,t)
            heading=angle+math.degrees(math.atan2(2*t*bend,length))
            size=length*(.14+.12*math.sin(math.pi*t))*(1-.54*t)*min(1,(1.06-t)*3.05)
            if family=="lace":
                for side in (-1,1):
                    # Shorten inward-facing pinnae near the divergence of two fronds.
                    clearance=.66 if ((j==0 and side==-sign) or (j==1 and side==sign)) and t<.43 else 1
                    branch=heading+side*r2.uniform(43,66)
                    dist=size*r2.uniform(.74,1.13)*clearance
                    curve=-side*r2.uniform(.06,.22)*dist
                    plant.stem(origin,branch,dist,curve,1.55,.81)
                    for n in range(7):
                        loc=curved(origin,branch,dist,curve,.12+.11*n)
                        for s in (-1,1):
                            span=dist*(.22+.12*math.sin(math.pi*n/7))*(1-.59*n/7)
                            plant.blade(loc,branch+s*r2.uniform(38,61),span,span*.16,-s*span*.24,r2.uniform(.46,.85))
                    plant.blade(curved(origin,branch,dist,curve,.87),branch,dist*.23,dist*.025,curve*.10,.72)
            elif family=="sail":
                side=(-1)**k
                leaf=heading+side*r2.uniform(40,72)
                pet=size*r2.uniform(.15,.31)
                plant.stem(origin,leaf,pet,-side*2,1.75)
                span=size*r2.uniform(.86,1.30)
                plant.blade(curved(origin,leaf,pet,-side*2,1),leaf,span,
                            span*r2.uniform(.22,.34),side*span*r2.uniform(-.1,.31),r2.uniform(.35,.73),True)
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
                    # Each ripe vessel settles below its hook, independent of pedicel direction.
                    hang=90+side*r2.uniform(8,29)
                    plant.vessel(base,hang,span,span*r2.uniform(.26,.38),r2.uniform(.40,.73))
                if k<3:
                    plant.blade(origin,heading-side*48,size*.65,size*.065,-side*3,.57)
        tip=curved(p,angle,length,bend,1)
        heading=angle+math.degrees(math.atan2(2*bend,length))
        if family=="lantern":
            tip_bend=-sign*22
            plant.stem(tip,heading,11,tip_bend,1.4)
            plant.vessel(curved(tip,heading,11,tip_bend,1),77+sign*12,16,4.9,.55)
        else:
            if family=="lace":
                plant.blade(tip,heading,14,2.5,sign*3,.70)
            else:
                plant.blade(tip,heading,46,10,7,.62,True)
    return plant

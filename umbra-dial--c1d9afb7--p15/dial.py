"""Physical dial and fold pattern. All distances are measured in millimetres."""
import math
from dataclasses import dataclass
from drawing import Sheet, INK, RUST, TEAL, LIGHT, FAINT, WHITE

PAGES = {"a4":(210,297),"letter":(215.9,279.4)}


@dataclass(frozen=True)
class Spec:
    latitude: float
    radius: float
    style: float
    paper: str

    @property
    def run(self):
        return self.style * math.cos(math.radians(self.latitude))

    @property
    def rise(self):
        return self.style * abs(math.sin(math.radians(self.latitude)))

    @property
    def pole(self):
        return "NORTH" if self.latitude > 0 else "SOUTH"

    @property
    def lat_label(self):
        return f"{abs(self.latitude):g}° {'N' if self.latitude > 0 else 'S'}"

    def validate(self):
        if not all(math.isfinite(v) for v in [self.latitude, self.radius, self.style]):
            raise ValueError("all dimensions and latitude must be finite")
        if not 0 < abs(self.latitude) < 90:
            raise ValueError("latitude must lie strictly between the equator and a pole")
        w,_ = PAGES[self.paper]
        if not 58 <= self.radius <= w/2-13:
            raise ValueError(f"radius must be from 58 to {w/2-13:g} mm on {self.paper}")
        if not 20 <= self.style <= self.radius-8:
            raise ValueError(f"style length must be from 20 to {self.radius-8:g} mm")
        if self.rise < 5 or self.run < 10:
            raise ValueError(f"pattern needs rise >= 5 and run >= 10 mm; calculated rise "
                             f"{self.rise:.2f}, run {self.run:.2f}; use a longer style if it fits")


def direction(lat, hour):
    h = math.radians(15*(hour-12))
    a = math.atan2(math.sin(math.radians(lat))*math.sin(h),math.cos(h))
    return math.sin(a), -math.cos(a)


def points_on_arc(cx,cy,r):
    return [(cx+r*math.cos(math.radians(i)),cy-r*math.sin(math.radians(i)))
            for i in range(180,-1,-1)]


def chevron(s,x,y):
    s.path([(x-1.5,y+2.1),(x,y),(x+1.5,y+2.1)],ink=TEAL,width=.65)


def header(s,spec,part,title):
    s.line(13,14,s.w-13,14,ink=TEAL,width=.55)
    s.text(13,21,"UMBRA  /  FIELD INSTRUMENTS",2.9,"bold",TEAL)
    s.text(s.w-13,21,f"{spec.paper.upper()}   /   {part} OF 02",2.9,"mono",INK,"end")
    s.text(13,35,title,10,"serif")
    s.text(s.w-13,35,spec.lat_label,6.4,"serif",TEAL,"end")
    s.line(13,40,s.w-13,40,ink=LIGHT)


def footer(s,spec):
    y = s.h-31
    s.line(13,y,s.w-13,y,ink=LIGHT)
    s.text(13,y+7,"PRINT CHECK",2.9,"bold",TEAL)
    s.text(13,y+13,"Measure both axes at actual size.",3.35)
    s.text(13,y+20,"R %g  /  STYLE %g mm"%(spec.radius,spec.style),2.8,"mono")
    x,base = s.w-72,s.h-10
    s.line(x,base,x+50,base,width=.4,tag="scale-x")
    s.line(x+50,base,x+50,base-20,width=.4,tag="scale-y")
    for i in range(11):
        s.line(x+5*i,base-2-(i%2==0),x+5*i,base,width=.3)
    for j in range(5):
        s.line(x+48,base-5*j,x+50,base-5*j,width=.3)
    s.text(x+19,base-4,"50 mm",3,"mono")
    s.text(x+46,base-14,"20 mm",3,"mono",anchor="end")


def rim_steps(spec):
    """Finest interval with at least 1 mm between centrelines at the inner rim."""
    steps = []
    for hour in range(6, 18):
        for step in (15, 30, 60):
            rays = [direction(spec.latitude, hour + m / 60) for m in range(0, 61, step)]
            clearance = min(math.dist(a, b) for a, b in zip(rays, rays[1:]))
            if clearance * (.945 * spec.radius) >= 1.0:
                break
        steps.append(step)
    return steps


def face(spec):
    s = Sheet(*PAGES[spec.paper])
    header(s,spec,"01","Horizontal sundial")
    cx,r = s.w/2,spec.radius
    cy = 61+r
    s.text(cx,48,"TRUE "+spec.pole,3.05,"bold",TEAL,"middle")
    noon_above = spec.run >= .835*r
    s.line(cx,53 if noon_above else 56.5,cx,51,ink=TEAL,width=.58)
    chevron(s,cx,50.4)
    outline = points_on_arc(cx,cy,r)+[(cx+r,cy+12),(cx+r-8,cy+20),
                                      (cx-r+8,cy+20),(cx-r,cy+12)]
    s.path(outline,ink=INK,width=.55,fill=FAINT,closed=True,tag="plate-outline")
    s.path(points_on_arc(cx,cy,r*.945),ink=TEAL,width=.33)
    s.path(points_on_arc(cx,cy,r*.805),ink=LIGHT,width=.28)
    # Suppress numeral collisions on tight low-latitude scales, preserving noon and endpoints.
    printed = []
    for h in [12,6,18,9,15,8,16,10,14,7,17,11,13]:
        dx,dy = direction(spec.latitude,h)
        label = (cx+r*.876*dx, cy+r*.876*dy)
        if all(abs(label[0]-x)>7.7 or abs(label[1]-y)>4.7 for x,y in printed):
            printed.append(label)
            label_y = 59.5 if h==12 and noon_above else label[1]+1.5
            s.text(label[0],label_y,f"{h:02d}",4.6,"serif",INK,"middle")
    steps = rim_steps(spec)
    for i in range(49):
        if i < 48 and (i % 4) * 15 % steps[i // 4]:
            continue
        h = 6+i/4
        dx,dy = direction(spec.latitude,h)
        def at(factor):
            return (cx+r*factor*dx, cy+r*factor*dy)
        start = .946 if i%4==0 else (.96 if i%2==0 else .974)
        s.path([at(start),at(.994)],ink=TEAL,width=.29,tag=f"tick-{360+i*15}")
        if i%4==0:
            s.path([(cx,cy),at(.798)],ink=TEAL if h==12 else INK,
                   width=.46 if h==12 else .23,tag=f"hour-{int(h):02d}")
    s.line(cx,cy,cx,cy-spec.run,ink=RUST,width=.55,tag="mount")
    s.line(cx-1.6,cy-spec.run,cx+1.6,cy-spec.run,ink=RUST,width=.6)
    s.path([(cx-1.4,cy+2),(cx,cy),(cx+1.4,cy+2)],ink=RUST,width=.5)
    left, right = ("WEST  /  AM","PM  /  EAST") if spec.latitude>0 else ("EAST  /  PM","AM  /  WEST")
    s.text(cx-r+6,cy+10,left,2.8,"bold",TEAL)
    s.text(cx+r-6,cy+10,right,2.8,"bold",TEAL,"end")
    s.text(cx,cy+9,"A",3.25,"bold",RUST,"middle")
    s.text(cx,cy+16,"A P P A R E N T   S O L A R   T I M E",2.55,"mono",INK,"middle")
    y = max(cy+30,177)
    s.text(13,y,"Setting the dial",5.9,"serif")
    s.text(13,y+7,"Level the plate. Point the arrow to geographic "+spec.pole.lower()+".",3.5)
    s.text(13,y+12.5,"Seat the low tip at A with the upright on the copper crossbar.",3.5)
    s.line(13,y+17,s.w-13,y+17,ink=LIGHT)
    s.text(13,y+24,"Reading the rim",5.3,"serif")
    s.text(13,y+30,"Extend the shadow from A. Count whole-hour rays from 12, then use the ticks.",3.42)
    s.text(13,y+35,"For the hour starting below, each space between rim ticks equals the step shown.",3.42)
    left, pitch = 45, (s.w-58)/12
    s.text(13,y+43,"HOUR",2.9,"bold",TEAL)
    s.text(13,y+50,"STEP (min)",2.9,"bold",TEAL)
    for k,step in enumerate(steps):
        x = left+(k+.5)*pitch
        s.text(x,y+43,f"{6+k:02d}",3.15,"mono",INK,"middle")
        s.text(x,y+50,str(step),3.25,"bold",TEAL,"middle")
    s.line(13,y+45,s.w-13,y+45,ink=LIGHT)
    s.text(13,y+57,"Sunlit hours only. Longitude, equation of time and daylight saving affect civil time.",3.15)
    footer(s,spec)
    return s


def pattern(spec):
    s = Sheet(*PAGES[spec.paper])
    header(s,spec,"02","Cut & fold the gnomon")
    x,y = 20,143
    a,b = spec.run,spec.rise
    tab = min(8,a*.3)
    s.text(13,49,"CUTTING PATTERN   /   1 : 1",2.9,"bold",TEAL)
    s.text(s.w-13,49,"THIN STIFF CARD",2.9,"mono",anchor="end")
    pts = [(x,y),(x+a,y-b),(x+a,y),(x+a-1,y+tab),(x+1,y+tab)]
    s.path(pts,ink=INK,width=.46,fill=FAINT,closed=True,tag="gnomon-outline")
    # Split the foot so each half can fold to a different side of the fin.
    s.line(x+a/2,y+tab,x+a/2,y,width=.45,tag="tab-slit")
    s.line(x,y,x+a,y,ink=RUST,width=.43,dash=[1.3,.85],tag="fold")
    s.line(x,y+tab+3,x,y+tab+6,ink=TEAL)
    s.line(x+a,y+tab+3,x+a,y+tab+6,ink=TEAL)
    s.line(x,y+tab+4.5,x+a,y+tab+4.5,ink=TEAL,width=.25)
    s.text(x+a/2,y+tab+10,f"{a:.1f} mm",3,"mono",TEAL,"middle")
    s.text(x-2.5,y+.7,"A",3.6,"bold",RUST,"end")
    rx = 114
    s.text(rx,79,"Profile",6.8,"serif")
    for i,(key,val) in enumerate([("STYLE",f"{spec.style:g} mm"),("RISE",f"{b:.1f} mm"),
                                  ("RUN",f"{a:.1f} mm"),("INCLINE",f"{abs(spec.latitude):g}°")]):
        yy=89+i*7.2
        s.text(rx,yy,key,2.9,"mono")
        s.text(s.w-14,yy,val,3.35,"bold",anchor="end")
    s.line(rx,117,s.w-14,117,ink=LIGHT)
    s.line(rx,125,rx+10,125,width=.5)
    s.text(rx+14,126,"Cut edge or slit",3.3)
    s.line(rx,133,rx+10,133,ink=RUST,width=.45,dash=[1.3,.85])
    s.text(rx+14,134,"Score and fold",3.3)
    s.line(13,171,s.w-13,171,ink=LIGHT)
    for i,(name,detail) in enumerate([
            ("Cut the profile","Cut around the dark outline, then slit between the two foot tabs."),
            ("Stand the fin","Score the dashed baseline. Fold one tab each way to a right angle."),
            ("Mount on the plate","Align the crease with the copper line, low tip at A. Tape both tabs flat."),
            ("Check the edge","Use a square to keep the fin upright. The sloping edge rises poleward.")]):
        yy=182+i*16
        s.text(13,yy,f"{i+1:02d}",3,"mono",TEAL)
        s.text(24,yy,name,4.65,"serif")
        s.text(24,yy+5.5,detail,3.4)
    footer(s,spec)
    return s

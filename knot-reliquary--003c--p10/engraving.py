"""Vector geometry and A4 typography for the Moth Vault edition."""
from math import atan2, cos, degrees, hypot, pi, sin
from xml.sax.saxutils import escape
from knot import N, E, S, W, neighbor

PAPER = "#f3ecda"
INK = "#222620"
DARK = "#17262a"
BRASS = "#c9a365"
MUTED = "#665e50"
RIBBONS = ["#ecad6e", "#7bc1b5", "#e6c994", "#d68b82", "#b4bd85", "#b4a4bd"]
MONO = "DejaVu Sans Mono,monospace"
SERIF = "Nimbus Roman,Times New Roman,serif"
PORT = [(0, .5), (.5, 0), (0, -.5), (-.5, 0)]


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


def xy(p):
    return " ".join(map(n, p))


def line(x1,y1,x2,y2,color,width=1):
    return f'<path d="M{xy((x1,y1))}L{xy((x2,y2))}" fill="none" stroke="{color}" stroke-width="{n(width)}"/>'


def circle(x,y,r,fill,stroke="none",width=1):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{n(width)}"/>'


def text(x,y,s,size=10,color=INK,font=MONO,align="start",spacing=0,italic=False):
    style = "italic" if italic else "normal"
    return f'<text x="{n(x)}" y="{n(y)}" font-family="{font}" font-size="{size}" fill="{color}" text-anchor="{align}" letter-spacing="{spacing}" font-style="{style}">{escape(str(s))}</text>'


def page(title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="210mm" height="297mm" viewBox="0 0 700 990"><title>{escape(title)}</title>'
            f'<rect width="700" height="990" fill="{PAPER}"/>' + ''.join(body) + '</svg>\n')


def bezier_path(fn, parts, start=0, stop=1):
    """Hermite cubic segments approximate a smooth polar curve, including its tangent."""
    values = []
    dt = .00001
    def velocity(t):
        a, b = fn(t - dt), fn(t + dt)
        return [(v - u) / (2*dt) for u, v in zip(a, b)]
    for i in range(parts):
        a = start + (stop-start)*i/parts
        b = start + (stop-start)*(i+1)/parts
        p, q, va, vb = fn(a), fn(b), velocity(a), velocity(b)
        c1 = [x + v*(b-a)/3 for x,v in zip(p,va)]
        c2 = [x - v*(b-a)/3 for x,v in zip(q,vb)]
        values.append("C" + xy(c1) + " " + xy(c2) + " " + xy(q))
    return ''.join(values)


class Engraving:
    def __init__(self, d):
        self.d = d
        self.step = 138 / d.rows
        self.width = min(13, self.step*.32, (2*pi*100/d.cols)*.36)
        self.cords = []
        for loop in d.loops:
            path = ["M" + xy(self.tile(loop[0])(0))]
            for s in loop:
                path.append(bezier_path(self.tile(s), 3))
                cap = self.cap(s)
                if cap:
                    path.append(bezier_path(cap, 6))
            self.cords.append(''.join(path) + "Z")
        self.bridges = {}
        for number, (i, s) in d.over.items():
            fn = self.tile(s)
            # Clip a bridge in physical space so dense inner rings keep distinct crossings.
            speed = hypot(*(b-a for a,b in zip(fn(.499),fn(.501)))) / .002
            half = min(.44, self.width*.87/speed)
            self.bridges[number] = (i, "M" + xy(fn(.5-half)) + bezier_path(fn, 3, .5-half, .5+half))

    def pos(self, col, row):
        radius = 100 + (row + .5)*self.step
        angle = (col + .5)*2*pi/self.d.cols - pi/2 + .36*(radius-100)/138
        return radius*cos(angle), radius*sin(angle)

    def tile(self, s):
        a, b = PORT[s.enter], PORT[s.leave]
        if abs(s.enter-s.leave) == 2:
            return lambda t: self.pos(s.col+(1-t)*a[0]+t*b[0], s.row+(1-t)*a[1]+t*b[1])
        return lambda t: self.pos(s.col+(1-t)**2*a[0]+t*t*b[0], s.row+(1-t)**2*a[1]+t*t*b[1])

    def cap(self, s):
        r,c,p = s.row,s.col,s.leave
        if not ((p == S and r == 0) or (p == N and r == self.d.rows-1)):
            return None
        _, end, _ = neighbor(r,c,p,self.d.rows,self.d.cols,self.d.border)
        sign = 1 if (end-c) % self.d.cols == 1 else -1
        outside = 1 if p == N else -1
        base = r + outside*.5
        bulge = min(22 if p == N else 15, (238 if p == N else 100)*pi/self.d.cols)
        return lambda t: self.pos(c + sign*(.5-.5*cos(pi*t)), base + outside*bulge*sin(pi*t)/self.step)

    def draw(self, selected=None):
        is_study = selected is not None
        bg = PAPER if is_study else DARK
        parts = ['<defs>']
        for i, path in enumerate(self.cords):
            parts.append(f'<path id="c{i}" d="{path}"/>')
        for key, (_,path) in self.bridges.items():
            parts.append(f'<path id="b{key}" d="{path}"/>')
        parts.append('</defs>')
        def use(name, width, color, cap="round"):
            return (f'<use xlink:href="#{name}" fill="none" stroke="{color}" stroke-width="{n(width)}" '
                    f'stroke-linejoin="round" stroke-linecap="{cap}"/>')
        def ribbon(name, i, bridge=False):
            w = self.width if not is_study else self.width*.55
            if bridge:
                parts.append(use(name, w+3.8 if not is_study else w+2.8,bg,"butt"))
            if is_study:
                parts.append(use(name, w if i == selected else 1.7, INK if i == selected else "#c9c1af","butt"))
            else:
                color = RIBBONS[i%len(RIBBONS)]
                for weight, tint in [(1, "#ead6ac"),(.82,"#423b31"),(.65,color),(.13,"#554a3d")]:
                    parts.append(use(name, w*weight,tint,"butt"))
        for i in range(len(self.cords)):
            ribbon(f"c{i}",i)
        for key,(i,_) in self.bridges.items():
            ribbon(f"b{key}",i, True)
        if is_study:
            for number in sorted(set(map(abs,self.d.words[selected]))):
                r,c = self.d.crossings[number-1]
                x,y = self.pos(c,r)
                parts.append(circle(x,y,6.6,PAPER,INK,.7))
                parts.append(text(x,y+2.6,str(number),7.4,align="middle"))
            s = self.d.loops[selected][0]
            fn = self.tile(s)
            a, b = fn(.015), fn(.1)
            angle = degrees(atan2(b[1]-a[1],b[0]-a[0]))
            parts.append(f'<path transform="translate({xy(a)}) rotate({n(angle)})" d="M8 0L-6 -4.5L-6 4.5Z" fill="#ab482e" stroke="{PAPER}" stroke-width="1.3"/>')
        return ''.join(parts)


def moth():
    """Mirror hand-drawn wing outlines; etch each wing with curved veins and eye spots."""
    wing = []
    def shape(path, fill, stroke, width):
        return f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>'
    wing.append(shape("M2,-2 C16,-33 44,-44 62,-41 C58,-26 53,-5 31,6 C19,12 10,6 2,-2Z","#ca9b6a","#efcb90",1.2))
    wing.append(shape("M4,4 C20,3 34,-2 46,-9 C45,1 48,12 38,22 C32,28 25,24 24,31 Q20,38 17,33 Q13,23 7,22Z","#c98f70","#efd1a3",1.1))
    for j in range(10):
        t = j/9
        x,y = 59-28*t,-38+42*t
        wing.append(shape(f"M4,0 Q{n(19+11*t)},{n(-24+18*t)} {n(x)},{n(y)}","none","#5a4234",.72))
    for j in range(6):
        wing.append(shape(f"M6,6 Q{15+j},14 {18+j*4},{30-j*3}","none","#624736",.65))
    wing.append(shape("M8,-6 Q37,-14 54,-35 M12,0 Q36,-2 53,-25","none","#614735",1.1))
    wing.extend([circle(33,-16,6,"#534838","#f1d3a4",1),circle(33,-16,3.5,"#c6af84"),circle(33,-16,1.7,"#413e35")])
    for j in range(7):
        wing.append(circle(26+j*3.7,5-j*3.6,1,"#f0d7ab"))
    wing.append(shape("M2,-13 Q9,-32 20,-35 Q14,-26 3,-16","none","#dfc9a2",1))
    halves = ''.join(wing)
    body = shape("M0,-18 C6,-16 5,-4 4,5 Q3,22 0,30 Q-4,19 -4,5 C-5,-4 -6,-16 0,-18Z","#dabe89","#3b382d",1)
    for y in range(-8,20,4):
        body += line(-3,y,3,y+1,"#7b644b",.8)
    return halves + '<g transform="scale(-1 1)">'+halves+'</g>'+body+circle(0,-16,3.4,"#d8bc93")


def orbit():
    parts = []
    for radius,width,col in [(278,.8,BRASS),(275,.6,"#67716a"),(269,.65,BRASS),(78,.8,BRASS),(73,.6,BRASS)]:
        parts.append(circle(0,0,radius,"none",col,width))
    for i in range(144):
        angle = i*2*pi/144
        inner = 264 if i % 6 == 0 else 270 if i % 2 == 0 else 272
        parts.append(line(inner*cos(angle),inner*sin(angle),274*cos(angle),274*sin(angle),BRASS,.65))
    for i in range(48):
        a = 2*pi*i/48
        parts.append(circle(75.5*cos(a),75.5*sin(a),.8,BRASS))
    parts.append(moth())
    return ''.join(parts)


def colophon(seed, idcode, label):
    return [line(33,942,667,942,MUTED,.8), text(33,959,f"KR / {idcode}    SEED {seed}",9,MUTED),
            text(667,959,label,9,MUTED,align="end")]


def edition(art, seed, idcode):
    d = art.d
    parts = [text(33,44,"K N O T   R E L I Q U A R Y",11),
             text(667,44,"ANNULAR STUDIES   /   SERIES I",10,align="end"),
             line(33,56,667,56,INK,.8), text(30,124,"The Moth Vault",73,font=SERIF),
             text(33,152,"A nocturne in continuous thread",20,MUTED,SERIF,italic=True),
             text(667,150,idcode,11,MUTED,align="end"),
             f'<rect x="31" y="180" width="638" height="640" fill="{DARK}"/>',
             f'<rect x="43" y="192" width="614" height="616" fill="none" stroke="{BRASS}" stroke-width=".65"/>']
    for x,y,sx,sy in [(56,205,1,1),(644,205,-1,1),(56,795,1,-1),(644,795,-1,-1)]:
        parts.append(f'<g transform="translate({x} {y}) scale({sx} {sy})"><path d="M0 36V0H36M4 22V4H22M1 1L22 22M8 15L15 8" fill="none" stroke="{BRASS}" stroke-width=".85"/></g>')
    parts += [f'<g transform="translate(350 500)">{orbit()}{art.draw()}</g>',
              text(34,859,"FIG. 1",10,MUTED), text(106,863,"An annular interlace",25,INK,SERIF,italic=True),
              text(665,858,"PIGMENT STUDY",10,MUTED,align="end"),
              line(33,878,667,878,MUTED,.65),
              text(34,901,f"{len(d.loops):02} CLOSED STRANDS",11),
              text(256,901,f"{len(d.crossings):03} CROSSINGS",11),
              text(665,901,f"{d.cols} SECTORS  /  {d.rows} RINGS",11,align="end")]
    parts += colophon(seed,idcode,"PLATE 01")
    return page("The Moth Vault · " + seed,parts)


def study(art, seed, idcode, strand, part=0):
    d = art.d
    word = d.words[strand]
    chunksize = 90
    chunks = max(1, (len(word)+chunksize-1)//chunksize)
    chunk = word[part*chunksize:(part+1)*chunksize]
    s = d.loops[strand][0]
    parts = [text(33,43,"K N O T   R E L I Q U A R Y",11),
             text(667,43,"COMPONENT ATLAS",11,align="end"),line(33,55,667,55,INK,.8),
             text(32,115,f"Strand {strand+1:02}",63,font=SERIF),
             text(667,109,f"FOLIO {part+1} / {chunks}",11,MUTED,align="end"),
             text(34,146,f"Start at ring {s.row+1}, sector {s.col+1}, port {'NESW'[s.enter]}. Follow the arrow.",12),
             f'<g transform="translate(350 420)">{art.draw(strand)}</g>',
             line(33,687,667,687,MUTED,.7),
             text(33,715,"Crossing sequence",26,INK,SERIF),
             text(667,713,f"{len(word)} VISITS",11,MUTED,align="end"),
             text(34,740,"+  passes over      −  passes under      Numbers match the diagram.",11)]
    if not word:
        parts.append(text(34,784,"This strand closes without a crossing.",18,MUTED,SERIF,italic=True))
    else:
        for k in range(0,len(chunk),15):
            parts.append(text(34,771+k//15*22," ".join(f"{v:+4d}".replace("-","−") for v in chunk[k:k+15]),11.5))
        parts.append(text(34,915,f"Visits {part*chunksize+1}–{part*chunksize+len(chunk)} of {len(word)}.  "
                          + ("Return to the starting arrow." if part==chunks-1 else "Continue on the next folio."),10,MUTED))
    parts += colophon(seed,idcode,f"STRAND {strand+1:02}")
    return page(f"Strand {strand+1} of The Moth Vault",parts)

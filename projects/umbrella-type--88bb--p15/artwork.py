"""Original screen-printed umbrella artwork. All geometry in 864 × 576 poster units."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from PIL import Image, ImageColor, ImageDraw, ImageFont

from mechanism import reveal_amount

W, H = 864, 576
CX, CY = W/2, 102
COLORS = {
    "poppy": dict(paper="#F6ECD6", ink="#172F3A", muted="#576C6C", rule="#BAAB90",
                  cloth=("#DF5639", "#EF9B69", "#F9C28B", "#D94A36", "#E98050", "#F4B47C"),
                  fabric_ink="#853D34", glint="#FFE8AF", drop="#A7B8AD"),
    "night": dict(paper="#18343D", ink="#FFF0D2", muted="#ABC5BB", rule="#577578",
                  cloth=("#6B8195", "#B1C6A3", "#E1C084", "#8282A1", "#84AAA7", "#D8CEAD"),
                  fabric_ink="#344E57", glint="#F3D8A1", drop="#4C747A"),
}
URW = Path("/usr/share/fonts/opentype/urw-base35")
DEJA = Path("/usr/share/fonts/truetype/dejavu")
CJK = Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
FONTS = {
    "caption": [URW/"URWBookman-DemiItalic.otf", DEJA/"DejaVuSerif-BoldItalic.ttf", "DejaVuSerif-BoldItalic.ttf"],
    "mono": [DEJA/"DejaVuSansMono.ttf", "DejaVuSansMono.ttf"],
    "cjk": [CJK],
}


@lru_cache(maxsize=320)
def font(role, size):
    for candidate in FONTS.get(role, [role]):
        try:
            return ImageFont.truetype(str(candidate), max(1, size))
        except OSError:
            continue
    raise ValueError(f"install a font for {role} or pass --font for the artwork")


def choose_face(text, override):
    faces = [override] if override else ["caption", "cjk"]
    for face in faces:
        try:
            facefont = font(face, 26)
        except ValueError:
            continue
        absent = bytes(facefont.getmask("\U0010ffff"))
        if all(c == " " or bytes(facefont.getmask(c)) != absent for c in text):
            return face
    raise ValueError(f"missing font coverage for {text!r}; pass --font /path/to/font.ttf")


class Canvas:
    def __init__(self, width, background):
        self.s = width/W
        self.image = Image.new("RGBA" if background is None else "RGB", (width, round(H*self.s)), background)
        self.pen = ImageDraw.Draw(self.image)

    def xy(self, xy):
        return tuple(round(x*self.s) for x in xy)

    def poly(self, points, fill):
        self.pen.polygon([self.xy(p) for p in points], fill=fill)

    def line(self, pts, fill, width=1):
        self.pen.line([self.xy(p) for p in pts], fill=fill, width=max(1, round(width*self.s)), joint="curve")

    def circle(self, x, y, r, fill):
        self.pen.ellipse(self.xy((x-r, y-r, x+r, y+r)), fill=fill)

    def text(self, pos, value, face, size, color, anchor="la", stroke=0, stroke_color=None):
        self.pen.text(self.xy(pos), value, fill=color, font=font(face, round(size*self.s)), anchor=anchor,
                      stroke_width=round(stroke*self.s), stroke_fill=stroke_color)


def blend(a, b, v):
    return tuple(round(a*(1-v)+b*v) for a, b in zip(ImageColor.getrgb(a), ImageColor.getrgb(b)))


def shell_height(x, ex, ey, tx, ty):
    x = abs(x)
    if x <= ex:
        return ey*(x/ex)**1.55
    t = (x-ex)/(tx-ex)
    return ey+(ty-ey)*(.69*t+.31*t*t)


class Poster:
    def __init__(self, score, width, override=None):
        self.score = score
        self.width = width
        self.rig = score.rig
        self.frames = score.timeline()
        self.colors = COLORS[score.palette]
        self.faces = {t: choose_face(t, override) for t in [score.title] + [c.text for c in score.cues]}
        self.scale = min(326/(self.rig.inner+self.rig.outer), (451-CY)/self.rig.pose(0).runner)
        self.curve = [(286 + 263*i/max(1,len(self.frames)-1), 543-13*f.aperture)
                      for i, f in enumerate(self.frames)]

    def draw(self, fr):
        score, col = self.score, self.colors
        cv = Canvas(self.width*2, col["paper"])
        pose = self.rig.pose(fr.aperture)
        scale = self.scale
        ex, ey = [v*scale for v in pose.elbow]
        tx, ty = [v*scale for v in pose.tip]
        ry = pose.runner*scale
        self.header(cv)
        self.rain(cv, fr, ex, ey, tx, ty)
        # Fixed mast and bent handle, followed by projected panels and the exposed brace.
        cv.line([(CX, CY-15),(CX, 461)], col["ink"], 4)
        arc = [(CX-15+15*cos(pi*i/36), 461+15*sin(pi*i/36)) for i in range(37)]
        cv.line(arc+[(CX-30,453)], col["ink"], 9)
        cv.line(arc+[(CX-30,453)], col["cloth"][0], 5)
        self.cloth(cv, ex, ey, tx, ty)
        for sign in (-1, 1):
            elbow = (CX+sign*ex, CY+ey)
            tip = (CX+sign*tx, CY+ty)
            cv.line([(CX,CY),elbow,tip], col["fabric_ink"], 1.7)
            cv.line([(CX,CY+ry),elbow], col["ink"], 2.25)
            cv.circle(*elbow, 4.3, col["ink"])
            cv.circle(*elbow, 1.8, col["glint"])
            cv.circle(*tip, 2.7, col["ink"])
        cv.line([(CX,CY+ry-3),(CX,CY+ry+3)], col["ink"], 10)
        cv.circle(CX,CY,3.8,col["ink"])
        self.caption(cv, fr, pose)
        self.footer(cv, fr)
        return cv.image.resize((self.width, round(self.width*H/W)), Image.Resampling.LANCZOS)

    def header(self, cv):
        col, sc = self.colors, self.score
        title = sc.title
        face = self.faces[title]
        size = 30
        while font(face, round(size*cv.s)).getlength(title)/cv.s > 485:
            size -= 1
        cv.text((36,31), title, face, size, col["ink"], "lt")
        cv.text((W-36,36), f"{sc.bpm:g} BPM   /   {sc.fps} FPS", "mono", 13, col["muted"], "rt")

    def rain(self, cv, fr, ex, ey, tx, ty):
        # Integer cycles keep the rain continuous when the GIF loops.
        for j in range(68):
            q = (j*.61803398875) % 1
            t = (j*.41421356237 + 2*fr.index/len(self.frames)) % 1
            x = 41+q*(W-82)-12*t
            y = 74+421*t
            dx = x-CX
            if abs(dx) < tx+11 and y+11 > CY+shell_height(min(abs(dx),tx),ex,ey,tx,ty):
                continue
            if y < 85 or y > 472:
                continue
            length = 5+4*(j%3)
            cv.line([(x,y),(x-3.3,y+length)],self.colors["drop"],1.3)

    def cloth(self, cv, ex, ey, tx, ty):
        col = self.colors
        # Each horizontal section is cut by six curved gore lines. The lower seam scallops.
        for k, color in enumerate(col["cloth"]):
            u0, u1 = k/3-1, (k+1)/3-1
            def hem(u):
                return ty-10*(tx/300)*(sin(pi*3*(u+1))**2)
            def node(u,t):
                # Meridians converge at the crown and bow along the rib silhouette.
                radius = tx*t
                level = shell_height(radius,ex,ey,tx,ty)
                return (CX+u*radius, CY + level+(hem(u)-ty)*t*t)
            side0 = [node(u0,i/40) for i in range(41)]
            bottom = [node(u0+(u1-u0)*i/30,1) for i in range(31)]
            side1 = [node(u1,i/40) for i in range(40,-1,-1)]
            cv.poly(side0+bottom+side1,color)
            cv.line(side1, col["fabric_ink"], .85)
            cv.line(bottom,col["fabric_ink"],1.5)
            # Dashes form an original two-row weave on alternating printed gores.
            if k in (0, 2, 4):
                for row in range(6,21):
                    t = row/22
                    for h in range(3):
                        u = u0+(u1-u0)*(.18 + .25*h + .07*(row%2))
                        cv.line([node(u,t),node(u+.009,t+.018)], col["glint"],1.25)

    def type_layer(self, fr):
        cv = Canvas(self.width*2,None)
        self.caption(cv,fr,self.rig.pose(fr.aperture),transparent=True)
        return cv.image.resize((self.width,round(self.width*H/W)),Image.Resampling.LANCZOS)

    def caption(self, cv, fr, pose, transparent=False):
        cue = self.score.cues[fr.cue]
        col = self.colors
        spread = self.rig.spread(pose)
        endpoint = self.rig.pose(cue.peak)
        peak_spread = self.rig.spread(endpoint)
        if spread < .001:
            return
        text, face = cue.text, self.faces[cue.text]
        max_width = 1.83*endpoint.tip[0]*self.scale
        size = 95
        def extents():
            f = font(face,round(size*cv.s))
            return [f.getlength(ch)/cv.s for ch in text]
        advances = extents()
        while sum(advances) > max_width and size > 6:
            size -= 1
            advances = extents()
        total = sum(advances)
        left = 0.
        factor = pose.tip[0]/endpoint.tip[0]
        for ch, advance in zip(text, advances):
            u = (left+advance/2)/total
            left += advance
            alpha = reveal_amount(u,spread,peak_spread,cue.reveal)
            if alpha <= 0 or ch == " ":
                continue
            x = CX+(u-.5)*total*factor
            y = CY + pose.tip[1]*self.scale + size*.81 + (1-alpha)*11 + abs(2*u-1)**2*6
            if transparent:
                color = (*ImageColor.getrgb(col["ink"]), round(255*alpha))
                cv.text((x,y),ch,face,size*(.76+.24*alpha),color,"ms")
            else:
                cv.text((x,y),ch,face,size*(.76+.24*alpha),blend(col["paper"],col["ink"],alpha),
                        "ms",stroke=2.5,stroke_color=col["paper"])

    def footer(self, cv, fr):
        c = self.colors
        cv.line([(36,511),(W-36,511)],c["rule"])
        cv.text((36,530), f"CUE  {fr.cue+1:02} / {len(self.score.cues):02}", "mono", 14, c["ink"], "lt")
        cv.line(self.curve,c["rule"],1.4)
        cv.line(self.curve[:fr.index+1] if fr.index else [self.curve[0]]*2,c["ink"],1.6)
        cv.circle(*self.curve[fr.index],3.3,c["ink"])
        cv.text((W-36,530),f"{fr.phase.upper()}  {fr.aperture:4.0%}","mono",14,c["ink"],"rt")

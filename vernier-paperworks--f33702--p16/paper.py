"""Two vector renderers for the teaching sheet. Scene coordinates are millimetres."""
from fractions import Fraction as F
from html import escape

INK = "#162e37"
BLUE = "#2154a0"
GOLD = "#a94f23"
MUTED = "#526873"
FAINT = "#c7d1cc"
PT = 72 / 25.4


def num(value):
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"


def display(value):
    return num(value) if 10**6 % F(value).denominator == 0 else str(value)


class Sheet:
    def __init__(self):
        self.shapes = []

    def line(self, name, x1, y1, x2, y2, color=INK, width=.24, dashed=False):
        self.shapes.append(("line", name, x1, y1, x2, y2, color, width, dashed))

    def text(self, x, y, value, size=3.15, color=INK, font="sans"):
        self.shapes.append(("text", x, y, str(value), size, color, font))

    def box(self, name, x, y, w, h):
        for i, (x1, y1, x2, y2) in enumerate([(x,y,x+w,y),(x+w,y,x+w,y+h),
                                                (x+w,y+h,x,y+h),(x,y+h,x,y)]):
            self.line(f"{name}-{i}", x1,y1,x2,y2, MUTED, .18, True)

    def svg(self):
        out = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
               '<title>Vernier Paperworks classroom sheet</title>',
               '<rect width="210" height="297" fill="white"/>']
        families = dict(sans="Helvetica,Arial,sans-serif", serif="Times New Roman,serif", mono="Courier New,monospace")
        for shape in self.shapes:
            if shape[0] == "line":
                _, name, x1,y1,x2,y2,c,w,dash = shape
                ds = ' stroke-dasharray="1.3 .9"' if dash else ""
                out.append(f'<line id="{name}" x1="{num(x1)}" y1="{num(y1)}" x2="{num(x2)}" y2="{num(y2)}" stroke="{c}" stroke-width="{num(w)}"{ds}/>')
            else:
                _,x,y,value,size,c,font = shape
                out.append(f'<text x="{num(x)}" y="{num(y)}" font-family="{families[font]}" font-size="{num(size)}" fill="{c}">{escape(value)}</text>')
        return "\n".join(out + ["</svg>", ""]).encode()

    def pdf(self):
        def rgb(color):
            return " ".join(num(int(color[i:i+2],16)/255) for i in (1,3,5))

        fonts = {"sans":"F1","serif":"F2","mono":"F3"}
        stream = []
        for shape in self.shapes:
            if shape[0] == "line":
                _,name,x1,y1,x2,y2,c,w,dashed = shape
                dash = f"[{num(1.3*PT)} {num(.9*PT)}] 0 d" if dashed else "[] 0 d"
                stream.append(f"{rgb(c)} RG {num(w*PT)} w {dash} {num(x1*PT)} {num((297-y1)*PT)} m {num(x2*PT)} {num((297-y2)*PT)} l S")
            else:
                _,x,y,value,size,c,font = shape
                value = value.replace(chr(92), chr(92)*2).replace("(", chr(92)+"(").replace(")",chr(92)+")")
                stream.append(f"BT /{fonts[font]} {num(size*PT)} Tf {rgb(c)} rg {num(x*PT)} {num((297-y)*PT)} Td ({value}) Tj ET")
        data = "\n".join(stream).encode("ascii")
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {num(210*PT)} {num(297*PT)}] "
             "/Resources << /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >> >> /Contents 7 0 R >>").encode(),
            *[f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} >>".encode()
              for name in ("Helvetica", "Times-Roman", "Courier")],
            f"<< /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream"]
        buf = bytearray(b"%PDF-1.4\n")
        positions = [0]
        for i, obj in enumerate(objects,1):
            positions.append(len(buf))
            buf.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
        start = len(buf)
        buf.extend(f"xref\n0 {len(positions)}\n0000000000 65535 f \n".encode())
        for pos in positions[1:]:
            buf.extend(f"{pos:010d} 00000 n \n".encode())
        buf.extend(f"trailer\n<< /Size {len(positions)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
        return bytes(buf)


def stride(pitch):
    return next(s for s in (1, 2, 5, 10, 20, 50, 100) if s * pitch >= 7)


def ticks(page, kind, indices, point, pitch, seam, downward, color, highlights=()):
    every = stride(pitch)
    sign = 1 if downward else -1
    for i in indices:
        x = point(i)
        label = i % every == 0
        length = 7 if label else 4
        page.line(f"{kind}-{i}", x,seam,x,seam+sign*length,color,.22 if label else .16)
        if label:
            page.text(x-.75, seam + (11 if downward else -8.2), i, 2.55, color, "mono")
        if i in highlights:
            page.line(f"hit-{kind}-{i}", x,seam+sign*1.1,x,seam+sign*3.3,GOLD,.72)


def header(page, title, subtitle, tag):
    page.text(14,17,"VERNIER PAPERWORKS",3.7,INK,"mono")
    page.text(147,17,tag,3.2,BLUE,"mono")
    page.line("header",14,21,196,21)
    page.text(13,39,title,10,INK,"serif")
    page.text(14,49,subtitle,3.6,MUTED)


def specimen(kit, x=None, hits=()):
    page = Sheet()
    joined = x is not None
    name = kit.direction.capitalize()
    if joined:
        header(page,"Reading plate", f"{name} scale   /   simulated displacement {display(x)} mm", "TEACHER KEY")
    else:
        header(page,"Cut a vernier pair",f"{name} scale   /   two strips for a sliding coincidence exercise", "CUT SHEET  /  A4")
    p, n = kit.pitch, kit.divisions
    width = (kit.last-kit.first)*p
    origin = 22-kit.first*p
    # On the cut sheet, put the leftmost slider tick directly at the paper's x=22 mm.
    slider_origin = origin + x if joined else 22-min(0,kit.slider_offset(n))
    main_y, slider_y = 94, 94 if joined else 135
    page.text(14,63,"FIXED  /  MAIN INDEX M",3.5,BLUE,"mono")
    page.text(14,69,f"One interval = {display(p)} mm.   Multiply the printed index M by the pitch.",3.2)
    page.box("main-cut",16,75,max(width+12,40),main_y-75)
    ticks(page,"main",range(kit.first,kit.last+1),lambda i:origin+i*p,p,main_y,False,INK,
          {h["m"] for h in hits})
    if not joined:
        page.text(14,116,"MOVING  /  SLIDER INDEX J",3.5,BLUE,"mono")
        side = "rightward" if kit.direction=="direct" else "leftward"
        page.text(14,123,f"Count {side} from J0.   {n} intervals span {display(abs(kit.slider_offset(n)))} mm.",3.2)
    slide_x = slider_origin + min(0,kit.slider_offset(n))
    slide_width = abs(kit.slider_offset(n))
    if joined:
        page.box("slider-cut",slide_x-4,slider_y,slide_width+8,16)
    else:
        page.box("slider-cut",16,slider_y,max(slide_width+12,40),18)
    ticks(page,"slider",range(n+1),lambda j:slider_origin+kit.slider_offset(j),
          abs(kit.slider_offset(1)),slider_y,True,BLUE,{h["j"] for h in hits})
    if joined:
        page.text(14,133,"COINCIDENCE RECORD",3.5,BLUE,"mono")
        if hits:
            rows = [f"J{h['j']} / M{h['m']}  (gap {display(h['signed_gap_mm'])} mm)" for h in hits]
            for i,row in enumerate(rows[:6]):
                page.text(14,142+i*6,row,3.5,INK,"mono")
            if len(rows)>6:
                page.text(14,180,f"First 6 of {len(rows)} pairs. See marks.csv for all pairs.",3.3)
        else:
            page.text(14,144,"No pair falls within this tolerance. Compare signed gaps in marks.csv.",3.4)
    else:
        page.text(14,176,"Assemble the strips",6.6,INK,"serif")
        for i,line in enumerate([
            "1. Print at actual size (100%). Check both arms of the gauge below with a separate ruler.",
            "2. Cut along the dashed outlines. Place the slider's ticked edge against the main ticked edge.",
            "3. Start with both zeros aligned. Slide J0 to the right, keeping the two edges parallel.",
            "4. Record the main index M and slider index J of every apparent coincidence."]):
            page.text(14,186+i*7,line,3.35)
    page.line("footer-rule",14,224,196,224,MUTED,.16)
    page.text(14,236,"PRINT GAUGE",3.4,BLUE,"mono")
    page.line("gauge-x",20,267,70,267,INK,.35)
    page.line("gauge-y",20,267,20,247,INK,.35)
    page.line("gauge-end-x",70,265.5,70,268.5)
    page.line("gauge-end-y",18.5,247,21.5,247)
    page.text(32,273,"50 mm",3.4,INK,"mono")
    page.text(23,251,"20 mm",3.4,INK,"mono")
    page.text(96,239,"Geometry",5.6,INK,"serif")
    page.text(96,249,f"Main pitch  {display(p)} mm",3.45)
    page.text(96,257,f"Slider pitch  {display(abs(kit.slider_offset(1)))} mm",3.45)
    page.text(96,265,f"Least count  {display(kit.unit)} mm",3.45)
    page.text(96,273,f"J0 travel  0 to {display(kit.travel)} mm",3.45)
    page.line("bottom",14,280,196,280,MUTED,.16)
    page.text(14,287,"IDEAL SCALE GEOMETRY",2.85,MUTED,"mono")
    page.text(151,287,"210 x 297 mm",2.85,MUTED,"mono")
    return page

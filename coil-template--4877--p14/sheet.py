"""A millimetre drawing shared by the PDF and SVG writers."""
import math
import xml.etree.ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth

DARK, GREEN, LIGHT = "#192E2A", "#23635B", "#9CAEA9"
FONTS = {"sans": ("Helvetica", "Arial, sans-serif"), "bold": ("Helvetica-Bold", "Arial, sans-serif"),
         "serif": ("Times-Roman", "Georgia, serif"), "mono": ("Courier", "monospace")}


class Page:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.items = []

    def line(self, x1, y1, x2, y2, color=DARK, weight=.22, role=""):
        self.path([(x1, y1), (x2, y2)], color, weight, role)

    def path(self, points, color=DARK, weight=.22, role=""):
        self.items.append(("path", (points, color, weight, role)))

    def circle(self, x, y, r, color=DARK, weight=.22, role=""):
        self.items.append(("circle", (x, y, r, color, weight, role)))

    def text(self, x, y, label, size=3.2, font="sans", color=DARK, right=False):
        self.items.append(("text", (x, y, label, size, font, color, right)))

    def svg(self, file):
        root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                          width=f"{self.width}mm", height=f"{self.height}mm",
                          viewBox=f"0 0 {self.width} {self.height}")
        ET.SubElement(root, "title").text = "Tight coil worksheet - print actual size"
        for kind, args in self.items:
            if kind == "text":
                x, y, label, size, font, color, right = args
                element = ET.SubElement(root, "text", x=str(x), y=str(y), fill=color,
                                        attrib={"font-family": FONTS[font][1], "font-size":str(size),
                                                "font-weight":"bold" if font == "bold" else "normal",
                                                "text-anchor":"end" if right else "start"})
                element.text = label
                continue
            if kind == "circle":
                x, y, r, color, weight, role = args
                element = ET.SubElement(root, "circle", cx=str(x), cy=str(y), r=str(r))
            else:
                points, color, weight, role = args
                element = ET.SubElement(root, "polyline", points=" ".join(f"{x:.5f},{y:.5f}" for x,y in points))
            element.attrib.update({"fill":"none", "stroke":color, "stroke-width":str(weight)})
            if role:
                element.set("data-role", role)
        ET.ElementTree(root).write(file, encoding="utf-8", xml_declaration=True)


def pdf(pages, path):
    c = canvas.Canvas(str(path), pageCompression=1, invariant=1)
    c.setTitle("Tight coil worksheet")
    for page in pages:
        w, h = page.width, page.height
        c.setPageSize((w*mm, h*mm))
        for kind, args in page.items:
            if kind == "text":
                x, y, label, size, font, color, right = args
                c.setFillColor(HexColor(color))
                c.setFont(FONTS[font][0], size*mm)
                if right:
                    x -= stringWidth(label, FONTS[font][0], size*mm) / mm
                c.drawString(x*mm, (h-y)*mm, label)
            elif kind == "circle":
                x,y,r,color,weight,_ = args
                c.setLineWidth(weight*mm)
                c.setStrokeColor(HexColor(color))
                c.circle(x*mm, (h-y)*mm, r*mm)
            else:
                points,color,weight,_ = args
                c.setLineWidth(weight*mm)
                c.setStrokeColor(HexColor(color))
                p = c.beginPath()
                x,y = points[0]
                p.moveTo(x*mm, (h-y)*mm)
                for x,y in points[1:]:
                    p.lineTo(x*mm, (h-y)*mm)
                c.drawPath(p)
        c.showPage()
    c.save()


def fmt(n):
    return f"{n:.3f}".rstrip("0").rstrip(".")


def header(p, paper, index, count):
    end = p.width-15
    p.text(15,15,"PAPER QUILLING   /   TIGHT WINDING",3.2,"bold",GREEN)
    p.text(end,15,f"{paper}   /   {index:02d} OF {count:02d}",3.1,"mono",right=True)
    p.line(15,19,end,19,GREEN,.42)
    p.text(15,32,"Tight coil worksheet",10,"serif")
    p.text(15,40,"Print at 100%. Check both axes with a ruler before marking a strip.",3.4)
    p.text(15,53,"CUTTING RULE",3.1,"bold",GREEN)
    p.text(165,53,"150 mm tip to tip",3.1,right=True)
    y=61
    p.line(15,y,165,y,role="calibration-x")
    for i in range(151):
        height = 3 if i%10 == 0 else 2 if i%5 == 0 else 1
        p.line(15+i,y,15+i,y-height,weight=.16)
    for i in range(0,151,10):
        p.text(15+i-1,66,str(i),2.7,"mono")
    x=end-4
    p.line(x,50,x,70,role="calibration-y")
    for yy in (50,70):
        p.line(x-2,yy,x+2,yy)
    p.text(x-3,61,"20",2.8,"mono",right=True)
    p.text(15,74,"Keep the strip whole. Make any 150 mm advances on the top rule.",3.25)
    p.text(15,79,"Align your last mark (or the strip end) to the left tick on its row. Cut at the right tick.",3.25)


def draw_coil(p, row, x, y):
    c, angle = row.coil, row.angle
    radius = c.envelope(angle)
    p.circle(x,y,radius,GREEN,.17,"centered-gauge")
    # Hand winds counterclockwise in Cartesian coordinates. Segments stay
    # within ~0.003 mm sagitta and never exceed 5 degrees.
    step = min(math.pi/36, math.sqrt(.024 / max(radius,.001)))
    n = max(1, math.ceil(angle/step))
    points = []
    for j in range(n+1):
        t = angle*j/n
        r = c.initial+c.pitch*t
        points.append((x+r*math.cos(t), y-r*math.sin(t)))
    p.path(points,DARK,min(.12,c.thickness*.48),"strip-centerline")
    p.line(x+radius+.8,y,x+radius+2.5,y,GREEN,.17)
    p.line(x-radius-.8,y,x-radius-2.5,y,GREEN,.17)


def draw_row(p,row,y):
    x2=p.width-15
    p.line(15,y,x2,y,GREEN,.32)
    p.text(15,y+6,f"{row.index:02d}   /   {row.name}",3.6,"bold",GREEN)
    p.text(15,y+17,f"{fmt(row.coil.length)} mm",7.7,"serif")
    p.text(15,y+24,f"{row.qty} strips   /   {fmt(row.total)} mm total",3.15)
    p.text(15,y+32,row.walk(),2.9,"mono")
    # The two vertical tick centerlines locate the physical cut on the strip.
    _, stop = row.cut_steps()
    base = y+40
    p.line(15,base,15+stop,base,GREEN,.14,"cut-span")
    p.line(15,base-2,15,base+2,GREEN,.22,"cut-start")
    p.line(15+stop,base-2,15+stop,base+2,GREEN,.22,"cut-stop")
    big = row.radius>15
    cx,cy=(p.width/2,y+49+row.radius) if big else (p.width*.48,y+20)
    draw_coil(p,row,cx,cy)
    rx=x2-54
    p.text(rx,y+7,"WINDING SPECIFICATION",2.8,"bold",GREEN)
    for k,(label,value) in enumerate([
        ("Paper / core R",f"{fmt(row.coil.thickness)} / {fmt(row.coil.mandrel)} mm"),
        ("Turns",f"{row.angle/math.tau:.3f}"),
        ("Gauge dia.",f"{row.radius*2:.2f} mm")]):
        yy=y+15+7*k
        p.text(rx,yy,label,3.2)
        p.text(x2,yy,value,3.15,"mono",right=True)

    if row.trials:
        band = y+row.base_height
        p.line(15,band,x2,band,LIGHT,.16)
        p.text(15,band+6,"PAPER THICKNESS TRIAL",2.9,"bold",GREEN)
        p.text(15,band+12,"Same strip and mandrel",3.1)
        for x,trial in zip((78,137),row.trials):
            p.text(x,band+6,f"{fmt(trial.thickness)} mm paper",3.1,"bold")
            p.text(x,band+12,f"{trial.turns:.3f} turns  /  {trial.diameter:.2f} mm gauge",3.0)


def pages_for(rows, paper, dimensions):
    w,h=dimensions
    groups=[[]]
    y=84
    for row in rows:
        if y+row.height>h-35:
            if not groups[-1]:
                raise ValueError(f"{row.name}: template too large for {paper}")
            groups.append([])
            y=84
        if y+row.height>h-35:
            raise ValueError(f"{row.name}: template too large for {paper}")
        groups[-1].append(row)
        y+=row.height
    pages=[]
    for i,group in enumerate(groups,1):
        p=Page(w,h)
        header(p,paper,i,len(groups))
        y=84
        for row in group:
            draw_row(p,row,y)
            y+=row.height
        p.line(15,y,w-15,y,GREEN,.32)
        p.text(15,y+7,"PAGE SUBTOTAL",3,"bold",GREEN)
        p.text(w-15,y+7,f"{sum(r.qty for r in group)} strips   /   {fmt(sum(r.total for r in group))} mm",3.6,"bold",right=True)
        p.line(15,h-22,w-15,h-22,LIGHT)
        p.text(15,h-16,"Match the mandrel center to each 1:1 spiral. The outer ring marks centered clearance.",3.05)
        p.text(15,h-10,"Gauge dia. = twice the maximum outer radius. Tension, glue and springback affect the finished coil.",2.95)
        pages.append(p)
    return pages

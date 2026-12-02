"""Print the same millimetre paths to PDF and SVG. All coordinates run downwards."""
from html import escape
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from geometry import PAPERS

INK = "#20323a"
TEAL = "#087767"
RUST = "#b34e2d"
MUTED = "#637981"
GHOST = "#bcc9c9"
STYLES = {
    "cut": (INK,.44,()), "fold": (RUST,.32,(2.0,1.15)),
    "axis": (MUTED,.21,(3,1,0.6,1)), "notch": (TEAL,.48,()),
    "trim": (TEAL,.26,(1.2,0.9)), "cross": (TEAL,.30,()), "frame": (GHOST,.18,()), "ruler": (INK,.32,()),
}


class Writer:
    def __init__(self, width, height, canvas=None):
        self.w,self.h,self.pdf = width,height,canvas
        self.xml = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.5f}mm" height="{height:.5f}mm" viewBox="0 0 {width:.5f} {height:.5f}">']
        if canvas:
            canvas.saveState()
            canvas.translate(0,height*mm)
            canvas.scale(mm,-mm)

    def stroke(self, points, kind):
        color,thick,dash = STYLES[kind]
        coords = " ".join(f"{x:.4f},{y:.4f}" for x,y in points)
        attr = ' stroke-dasharray="'+' '.join(map(str,dash))+'"' if dash else ''
        self.xml.append(f'<polyline class="{kind}" points="{coords}" fill="none" stroke="{color}" stroke-width="{thick}" stroke-linejoin="round"{attr}/>')
        if self.pdf:
            c = self.pdf
            c.setStrokeColor(HexColor(color))
            c.setLineWidth(thick)
            c.setLineJoin(1)
            c.setDash(dash)
            p = c.beginPath()
            p.moveTo(*points[0])
            for x,y in points[1:]:
                p.lineTo(x,y)
            c.drawPath(p)

    def text(self,x,y,text,size=3.2,font="Helvetica",color=INK,*,right_align=False):
        bold = "Bold" in font
        family = "monospace" if "Courier" in font else "sans-serif"
        anchor = ' text-anchor="end"' if right_align else ""
        self.xml.append(f'<text{anchor} x="{x:.4f}" y="{y:.4f}" fill="{color}" font-size="{size}" font-family="{family}" font-weight="{"bold" if bold else "normal"}">{escape(text)}</text>')
        if self.pdf:
            c = self.pdf
            c.saveState()
            c.translate(x,y)
            c.scale(1,-1)
            c.setFillColor(HexColor(color))
            c.setFont(font,size)
            if right_align:
                c.drawRightString(0,0,text)
            else:
                c.drawString(0,0,text)
            c.restoreState()

    def clip(self, frame):
        x,y,w,h = frame
        self.xml.append(f'<defs><clipPath id="tile"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath></defs><g clip-path="url(#tile)">')
        if self.pdf:
            self.pdf.saveState()
            rect = self.pdf.beginPath()
            rect.rect(x,y,w,h)
            self.pdf.clipPath(rect, stroke=0,fill=0)

    def unclip(self):
        self.xml.append("</g>")
        if self.pdf:
            self.pdf.restoreState()

    def finish(self,path=None):
        self.xml.append("</svg>")
        if path:
            Path(path).write_text("\n".join(self.xml)+"\n",encoding="utf-8")
        if self.pdf:
            self.pdf.restoreState()
            self.pdf.showPage()


def rect(x,y,w,h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]


def scale_bar(writer,x,y):
    writer.stroke([(x,y),(x+50,y)],"ruler")
    for i in range(11):
        h = 3 if i%5 == 0 else 1.6
        writer.stroke([(x+5*i,y-h),(x+5*i,y+0.5)],"ruler")


def cover(pdf, job, tiles, report):
    w,h = PAPERS[job.paper]
    p = Writer(w,h,pdf)
    # Cover is informational; keep its content within the requested printer margin.
    # Scale this page's layout independently of the true-size pattern pages.
    plot_w,plot_h = 174,237
    margin = max(job.margin,12)
    scale = min((w-2*margin)/plot_w,(h-2*margin-12)/plot_h,1)
    c = pdf
    c.saveState()
    c.translate(margin,margin)
    c.scale(scale,scale)
    t = p.text
    t(0,4,"PAPER FORMS   /   FIELD PATTERN 12",3,"Courier-Bold",TEAL)
    t(0,21,"Lantern Gores",13,"Helvetica-Bold")
    t(1,30,"A full-scale master for a spherical paper shell",4.0,color=MUTED)
    p.stroke([(0,36),(174,36)],"frame")
    t(0,47,f"{job.diameter:g} mm",8,"Helvetica-Bold")
    t(63,47,str(job.gores),8,"Helvetica-Bold")
    t(110,47,f"{job.tab:g} mm",8,"Helvetica-Bold")
    for x,caption in [(0,"TARGET DIAMETER"),(63,"PIECES TO TRACE"),(110,"GLUE TAB LIMIT")]:
        t(x,54,caption,2.8,"Courier",MUTED)
    t(0,67,"01   Join the sheets",5.1,"Helvetica-Bold")
    rows,cols = tiles[-1]["row"],tiles[-1]["column"]
    t(0,74,f"{len(tiles)} {job.paper} tile(s)  /  {cols} across x {rows} down",3.4)
    t(0,81,"Print at 100%. Check the rulers. Lay left to right, row by row.",3.3)
    t(0,87,"Row 2 onward: trim TOP. Column 2 onward: trim LEFT.",3.3)
    t(0,93,"At interior tiles trim BOTH edges on the marked frame.",3.3)
    t(0,99,f"Match the crosses in the {job.overlap:g} mm overlap and tape.",3.3)
    cw = min(21,65/cols)
    ch = min(16,48/rows)
    for tile in tiles:
        x = 106+(tile["column"]-1)*cw
        y = 62+(tile["row"]-1)*ch
        p.stroke(rect(x,y,cw,ch),"frame")
        t(x+1,y+ch*.63,tile["id"],min(3.3,cw/4,ch*.65),"Courier",TEAL)
    p.stroke([(0,113),(174,113)],"frame")
    t(0,125,"02   Cut and match",5.1,"Helvetica-Bold")
    for y,k,s in [(136,"cut","Cut the continuous outside line."),
                  (144,"fold","Score each dashed tab root and fold inward."),
                  (152,"notch","Match 1, 2 or 3 short ink ticks on both edges."),
                  (160,"axis","Centreline: trace for orientation; do not cut.")]:
        p.stroke([(0,y-1),(13,y-1)],k)
        t(17,y,s,3.5)
    t(0,173,f"Trace {job.gores} identical pieces with the marked side up. Keep the tabs on the right.",3.5)
    t(0,180,"Glue each tab under the next piece, lining up the left cut edge with the tab root.",3.5)
    t(0,187,"Start at the equator. Work toward both tips and close the final seam last.",3.5)
    p.stroke([(0,196),(174,196)],"frame")
    t(0,207,"03   Check the model",5.1,"Helvetica-Bold")
    t(0,216,f"Pole to pole  {report['centre_mm']:.2f} mm      |      Equator width  {report['equator_mm']:.2f} mm",3.7)
    t(0,224,f"Flat curved edge  {report['plane_seam_mm']:.2f} mm   (+{report['seam_excess_percent']:.2f}% vs centre).",3.7)
    t(0,232,"Finite gores approximate a sphere. Material thickness and easing affect the final shape.",3.4,color=MUTED)
    c.restoreState()
    # This calibration is deliberately outside the scaled instructions.
    x0,y0 = margin,h-margin-1.5
    scale_bar(p,x0,y0)
    p.text(x0+54,y0,"50 mm   /   ACTUAL SIZE",3.1,"Courier-Bold",TEAL)
    p.finish()


def render(out,job,shape,art,tiles,marks,report):
    w,h = PAPERS[job.paper]
    pdf = Canvas(str(out/"pattern.pdf"), pagesize=(w*mm,h*mm), pageCompression=1,invariant=1)
    pdf.setTitle("Lantern Gores | full-size paper pattern")
    pdf.setAuthor("Lantern Gores")
    cover(pdf,job,tiles,report)
    # Where a tapered flap rejoins its fold, the cutting outline must stay
    # visible above the dashed score and the lighter registration marks.
    print_order = sorted(shape,key=lambda stroke: stroke.kind == "cut")
    master = Writer(*art)
    for s in print_order:
        master.stroke(s.points,s.kind)
    master.finish(out/"master.svg")
    (out/"tiles").mkdir()
    for tile in tiles:
        page = Writer(w,h,pdf)
        x,y,fw,fh = tile["page_frame_mm"]
        ox,oy = tile["origin_master_mm"]
        page.text(x,y-7,f"LANTERN GORES   /   {tile['id']}",5,"Helvetica-Bold")
        page.text(x+fw,y-7,f"{job.paper}  /  TRACE {job.gores}  /  100%",3.1,"Courier",TEAL,right_align=True)
        trims = tile["trim_edges"]
        if trims:
            action = "TRIM BOTH: TOP + LEFT" if len(trims)==2 else f"TRIM {trims[0].upper()}"
            action += "  /  FOLLOW DASHED FRAME"
        else:
            action = "FIRST SHEET  /  KEEP EDGES"
        page.text(x,y-1.7,action,2.9,"Courier-Bold",TEAL)
        page.stroke(rect(x,y,fw,fh),"frame")
        if "top" in trims:
            page.stroke([(x,y),(x+fw,y)],"trim")
        if "left" in trims:
            page.stroke([(x,y),(x,y+fh)],"trim")
        page.clip((x,y,fw,fh))
        for mx,my in marks:
            if ox<=mx<=ox+fw and oy<=my<=oy+fh:
                px,py = x+mx-ox,y+my-oy
                page.stroke([(px-2.3,py),(px+2.3,py)],"cross")
                page.stroke([(px,py-2.3),(px,py+2.3)],"cross")
        for s in print_order:
            page.stroke([(px-ox+x,py-oy+y) for px,py in s.points],s.kind)
        page.unclip()
        y_bar = y+fh+9
        scale_bar(page,x+1,y_bar)
        page.text(x+54,y_bar,"50 mm",3,"Courier")
        page.text(x+fw-52,y_bar,"PRINT AT ACTUAL SIZE",3,"Courier-Bold",TEAL)
        page.finish(out/"tiles"/(tile["id"]+".svg"))
    pdf.save()

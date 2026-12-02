"""A4 landscape bench sheets, with explicit physical sizes on production pages."""
import math
from pathlib import Path
import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from proof import read_pack

INK, MUTED, LINE, ACCENT, STOCK = "#193D38", "#48645D", "#A9B8AC", "#A54332", "#F6F3E8"
W, H = landscape(A4)


def print_sheets(pack):
    # Embed the same faces for all viewers, including printers without core PDF fonts.
    fonts = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("Bench", str(fonts / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("BenchBold", str(fonts / "VeraBd.ttf")))
    m, plates = read_pack(pack)
    c = Canvas(str(pack / "workshop.pdf"), pagesize=(W,H), invariant=True, pageCompression=1)
    c.setTitle("Fore-edge | workshop plates")
    def label(x,y,s,size=9,font="Helvetica",color=INK):
        c.setFillColor(HexColor(color))
        c.setFont("Bench" if font == "Helvetica" else "BenchBold",size)
        c.drawString(x*mm,H-y*mm,s)
    def line(x,y,x2,y2,color=LINE,width=.7):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(width)
        c.line(x*mm,H-y*mm,x2*mm,H-y2*mm)
    def pic(img,x,y,w,h):
        c.drawImage(ImageReader(img),x*mm,H-(y+h)*mm,width=w*mm,height=h*mm)
    def ruler(x,y):
        line(x,y,x+50,y,INK,1)
        for k in range(11):
            line(x+5*k,y,x+5*k,y-(2 if k%2==0 else 1),INK)
        label(x,y+5,"50 mm   /   PRINT AT 100%",7,"Helvetica-Bold")
    def fit(path, x, y, maxw, maxh):
        with Image.open(path) as im:
            scale=min(maxw/im.width,maxh/im.height)
            pic(im,x,y,im.width*scale,im.height*scale)
    c.setFillColor(HexColor(STOCK))
    c.rect(0,0,W,H,fill=1,stroke=0)
    label(13,16,"BOOKBINDING   /   FORE-EDGE",9,"Helvetica-Bold",ACCENT)
    label(13,38,"The reveal proof",38,"Times-Bold")
    label(13,49,"Reconstructed from the two exported paint surfaces.",11)
    line(13,58,284,58,INK)
    label(13,68,"01   CLOSED",10,"Helvetica-Bold")
    label(13,76,"Cut tips face the eye.",9)
    fit(pack/"closed-proof.png",13,83,91,64)
    label(117,68,"02   FANNED",10,"Helvetica-Bold")
    label(117,76,f"Eye normal to the {m['design_fan_deg']:g}-degree fan.",9)
    fit(pack/"fanned-proof.png",117,83,166,74)
    line(13,163,284,163,INK)
    label(13,174,f"{m['leaves']} LEAVES",10,"Helvetica-Bold")
    label(13,182,f"{m['thickness_mm']:.3f} mm stock",10)
    label(79,174,"EXPOSED RECTO",10,"Helvetica-Bold")
    label(79,182,f"{m['ledge_mm']:.3f} mm per leaf",10)
    label(152,174,"CUT-TIP SHARE",10,"Helvetica-Bold")
    label(152,182,f"{100*math.cos(math.radians(m['design_fan_deg']))**2:.1f}% of fanned view",10)
    label(223,174,"ORIENTATION",10,"Helvetica-Bold")
    label(223,182,"Head at left, front leaf at top",10)
    label(13,199,"Comparison images are fitted to the page. Use the following full-size strips at the bench.",8,color=MUTED)
    c.showPage()
    for first in range(0,m["leaves"],6):
        last=min(first+6,m["leaves"])
        label(13,13,"FORE-EDGE    /    PRODUCTION STRIPS",8,"Helvetica-Bold",ACCENT)
        label(13,26,f"Leaves {first+1:03} to {last:03}",25,"Times-Bold")
        label(13,34,"Head at left. Read FACE from inner boundary to cut, then TIP from recto to verso.",10)
        label(13,41,"Both strips are actual size. Use as a paint reference or transfer guide on unbound practice stock.",9,color=MUTED)
        ruler(230,22)
        x=44
        # Very long edge lengths take the full bench width; their loupe gets a companion page.
        loupe_x = 182 if x + m["length_mm"] <= 175 else None
        def loupe(x0,y0,leaf):
            shown = min(72,m["length_mm"])
            height_factor=min(12, 9/(m["ledge_mm"]+m["thickness_mm"]))
            depth=m["ledge_mm"]*height_factor
            cut=m["thickness_mm"]*height_factor
            pic(Image.fromarray(plates["face"][leaf]),x0,y0,shown,depth)
            pic(Image.fromarray(plates["tip"][leaf]),x0,y0+depth,shown,cut)
            line(x0+shown+1,y0+depth,x0+shown+3,y0+depth,MUTED,.5)
            label(x0+shown+4,y0+depth+1,"cut",7,color=MUTED)
        if loupe_x:
            label(loupe_x,47,"INSPECTION ONLY   /   DO NOT CUT",8,"Helvetica-Bold",ACCENT)
            label(loupe_x,52,"Full length fitted; depth enlarged. FACE above TIP.",7,color=MUTED)
        label(x,52,"HEAD",8,"Helvetica-Bold")
        label(x+m["length_mm"]-4,52,"TAIL",8,"Helvetica-Bold")
        for i in range(first,last):
            top=57+(i-first)*22
            line(13,top,284,top)
            label(13,top+9,f"{i+1:03}",15,"Times-Bold")
            for surface,letter,offset,depth in [("face","F",3,m["ledge_mm"]),
                                                 ("tip","T",13,m["thickness_mm"])]:
                label(28,top+offset+2,surface.upper(),8,"Helvetica-Bold")
                pic(Image.fromarray(plates[surface][i]),x,top+offset,m["length_mm"],depth)
                for end in (x,x+m["length_mm"]):
                    line(end,top+offset-1.4,end,top+offset-.25,MUTED,.45)
            if loupe_x:
                loupe(loupe_x,top+3,i)
        line(13,191,284,191,INK)
        label(13,198,f"F  {m['ledge_mm']:.3f} mm     /     T  {m['thickness_mm']:.3f} mm     /     LENGTH  {m['length_mm']:g} mm",9)
        label(230,198,f"BENCH SHEET  {first//6+1:02} / {math.ceil(m['leaves']/6):02}",8,"Helvetica-Bold")
        c.showPage()
        if loupe_x is None:
            label(13,20,f"Inspection  /  leaves {first+1:03}-{last:03}",22,"Times-Bold")
            label(13,32,"NOT A CUT GUIDE. Full edge length fitted; depth enlarged. FACE above TIP, head at left.",10)
            for i in range(first,last):
                y=48+(i-first)*23
                label(13,y+5,f"{i+1:03}",13,"Helvetica-Bold")
                loupe(40,y,i)
            c.showPage()
    c.save()

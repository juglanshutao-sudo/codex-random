"""Physical poster imposition. Coordinates in the manifest start at top left."""
import argparse
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

PAPER = {"A4": (210, 297), "Letter": (215.9, 279.4), "A3": (297, 420)}
# Kept inside the printer's available area: L, T, R, B in millimetres.
BAND = (5, 10, 5, 5)
INK = HexColor("#173e37")
ACCENT = HexColor("#ae4024")


def measure(value):
    try:
        result = Fraction(str(value))
    except (ValueError, ZeroDivisionError):
        raise ValueError("Measurements must be finite decimal numbers.") from None
    if abs(result) > 100000 or result.denominator > 10**8:
        raise ValueError("Measurement out of range (maximum 100000 mm, 8 decimal places).")
    return result


def read_image(source):
    with Image.open(source) as opened:
        if opened.format not in ("PNG", "JPEG") or opened.width*opened.height > 20_000_000:
            raise ValueError("Choose a PNG or JPEG up to 20 megapixels.")
        img = ImageOps.exif_transpose(opened).convert("RGBA")
        white = Image.new("RGB", img.size, "white")
        white.paste(img, mask=img.getchannel("A"))
        return white


def plan(size, width="460", paper="A4", margins=("8","8","8","8"), overlap="12", orientation="auto"):
    width, overlap = measure(width), measure(overlap)
    margins = tuple(map(measure, margins))
    if width <= 0 or overlap < 0 or len(margins) != 4 or min(margins) < 0:
        raise ValueError("Width must be positive; four margins and overlap must be nonnegative.")
    media = PAPER.get(paper) if isinstance(paper, str) else paper
    if media is None or len(media) != 2:
        raise ValueError("Choose A4, A3, Letter, or a custom pair of dimensions.")
    pw, ph = sorted(map(measure, media))
    if pw <= 0 or ph > 2000:
        raise ValueError("Paper must be positive and at most 2000 mm on either side.")
    if orientation not in ("auto", "portrait", "landscape"):
        raise ValueError("Unknown paper orientation.")
    height = width * size[1] / size[0]
    l,t,r,b = (a+v for a,v in zip(margins, BAND))
    opts = {}
    for option, (page_w,page_h) in (("portrait",(pw,ph)),("landscape",(ph,pw))):
        a, z = page_w-l-r, page_h-t-b
        if min(a,z) < 50 or overlap >= min(a,z):
            continue
        cols = 1 + max(0, math.ceil((width-a)/(a-overlap)))
        rows = 1 + max(0, math.ceil((height-z)/(z-overlap)))
        opts[option] = (rows*cols,cols,rows,page_w,page_h,a,z)
    if orientation == "auto" and opts:
        orientation = min(opts,key=lambda k:opts[k][0])  # portrait wins a tie
    if orientation not in opts:
        raise ValueError("Need a 50 mm image window on each axis and overlap smaller than both sides.")
    pages, cols, rows, page_w,page_h,a,z = opts[orientation]
    if pages > 256:
        raise ValueError(f"This layout needs {pages} sheets; maximum 256.")
    tiles = []
    for row in range(rows):
        for col in range(cols):
            x, y = col*(a-overlap), row*(z-overlap)
            tiles.append(dict(id=f"R{row+1}C{col+1}", row=row+1, col=col+1,
                              crop=list(map(float,(x,y,min(width,x+a),min(height,y+z)))),
                              marks=[]))
    seams=[]
    # Registration points in waste strips above/below or left/right of the artwork.
    for i,tile in enumerate(tiles):
        for axis, offset, exists in (("x",1,tile["col"]<cols),("y",cols,tile["row"]<rows)):
            if not exists:
                continue
            other=tiles[i+offset]
            x0,y0,x1,y1 = tile["crop"]
            nx,ny,_,_=other["crop"]
            if axis=="x":
                cut=(x1+nx)/2
                points=[[cut,y0-2.5],[cut,y1+2.5]]
            else:
                cut=(y1+ny)/2
                points=[[x0-2.5,cut],[x1+2.5,cut]]
            idx=len(seams)
            seams.append(dict(tiles=[tile["id"],other["id"]],axis=axis,cut_mm=cut,points_mm=points))
            tile["marks"].append(idx)
            other["marks"].append(idx)
    return dict(schema=1, units="mm",origin="top-left",image_px=list(size),
                art_mm=[float(width),float(height)],paper_mm=list(map(float,(page_w,page_h))),
                margins_ltrb=list(map(float,margins)),guide_bands_ltrb=list(BAND),
                image_origin_on_page_mm=[float(l),float(t)],orientation=orientation,
                orientation_pages={k:v[0] for k,v in opts.items()},overlap_mm=float(overlap),
                columns=cols,rows=rows,tiles=tiles,seams=seams)


def make_tiles(img, doc):
    data=BytesIO()
    pw,ph=doc["paper_mm"]
    pdf=canvas.Canvas(data,pagesize=(pw*mm,ph*mm),pageCompression=1,invariant=True)
    pdf.setTitle("Poster Seams | Actual-size sheets")
    source=ImageReader(img)
    left,top=doc["image_origin_on_page_mm"]
    width,height=doc["art_mm"]
    for tile in doc["tiles"]:
        x0,y0,x1,y1=tile["crop"]
        pdf.setFont("Helvetica-Bold", 9)
        pdf.setFillColor(INK)
        pdf.drawString(left*mm,(ph-top+5)*mm,tile["id"])
        pdf.setFont("Helvetica",7)
        pdf.drawRightString((pw-doc["margins_ltrb"][2]-5)*mm,(ph-top+5)*mm,"100%  /  ACTUAL SIZE")
        pdf.saveState()
        clip=pdf.beginPath()
        clip.rect(left*mm,(ph-top-y1+y0)*mm,(x1-x0)*mm,(y1-y0)*mm)
        pdf.clipPath(clip,stroke=0)
        pdf.drawImage(source,(left-x0)*mm,(ph-top-height+y0)*mm,width=width*mm,height=height*mm)
        pdf.restoreState()
        pdf.setStrokeColor(ACCENT)
        pdf.setLineWidth(.22*mm)
        for idx in tile["marks"]:
            for x,y in doc["seams"][idx]["points_mm"]:
                px,py=(left+x-x0)*mm,(ph-top-y+y0)*mm
                pdf.line(px-1.6*mm,py,px+1.6*mm,py)
                pdf.line(px,py-1.6*mm,px,py+1.6*mm)
        # Four crop corners in the waste strips; final artwork remains ink-clean.
        pdf.setStrokeColor(INK)
        for dx, sx in ((0,-1),(x1-x0,1)):
            for dy, sy in ((0,-1),(y1-y0,1)):
                px,py=(left+dx)*mm,(ph-top-dy)*mm
                pdf.line(px+sx*.5*mm,py,px+sx*2*mm,py)
                pdf.line(px,py-sy*.5*mm,px,py-sy*2*mm)
        pdf.showPage()
    pdf.save()
    return data.getvalue()


def make_map(img, doc):
    out=BytesIO()
    c=canvas.Canvas(out,pagesize=(210*mm,297*mm),invariant=True,pageCompression=1)
    c.setTitle("Poster Seams | Assembly map and 100 mm ruler")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold",22)
    c.drawString(16*mm,274*mm,"Assembly map")
    c.setFont("Helvetica",10)
    w,h=doc["art_mm"]
    c.drawString(16*mm,266*mm,f"{w:.2f} x {h:.2f} mm    /    {len(doc['tiles'])} sheets    /    {doc['overlap_mm']:g} mm overlap")
    pw, ph = doc["paper_mm"]
    stock = next((name for name, dims in PAPER.items() if sorted(dims) == sorted((pw, ph))), "Custom")
    c.drawString(16*mm,260*mm,f"Tile stock: {stock} | {pw:g} x {ph:g} mm | {doc['orientation']}")
    s=min(177/w,147/h)*mm
    x,top=16*mm,254*mm
    thumb=img.copy()
    thumb.thumbnail((1200,1200))
    c.drawImage(ImageReader(thumb),x,top-h*s,width=w*s,height=h*s)
    # Boundaries at the midpoint of each shared strip; no label exceeds its cell.
    for tile in doc["tiles"]:
        x0,y0,x1,y1=tile["crop"]
        half=doc["overlap_mm"]/2
        x0+=half*(tile["col"]>1)
        y0+=half*(tile["row"]>1)
        x1-=half*(tile["col"]<doc["columns"])
        y1-=half*(tile["row"]<doc["rows"])
        c.setStrokeColor(ACCENT)
        c.rect(x+x0*s,top-y1*s,(x1-x0)*s,(y1-y0)*s)
        c.setFillColorRGB(1,1,1)
        fontsize=min(10,(x1-x0)*s/max(1,len(tile["id"])*.72),(y1-y0)*s*.65)
        cx=x+(x0+x1)*s/2
        cy=top-(y0+y1)*s/2
        tw=c.stringWidth(tile["id"],"Helvetica-Bold",fontsize)
        c.rect(cx-tw*.58,cy-fontsize*.62,tw*1.16,fontsize*1.24,fill=1,stroke=0)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold",fontsize)
        c.drawCentredString(cx,cy-fontsize*.35,tile["id"])
    c.setFont("Helvetica-Bold",13)
    c.drawString(16*mm,90*mm,"Trim and assemble")
    c.setFont("Helvetica",10)
    for j,line in enumerate(["1. Print tiles on the indicated paper, single-sided at actual size (100%).",
                             "2. Check this 100 mm ruler at actual size on A4 before assembly.",
                             "3. Lay out sheets by row and column. Keep the lower sheet untrimmed.",
                             "4. Cut the upper sheet along the line joining a pair of rust crosses.",
                             "5. Place its cut edge on the same crosses below, tape, then trim the perimeter.",
                             "    Align full rows first, then join rows. Black corner ticks show artwork limits."]):
        c.drawString(16*mm,(81-j*5)*mm,line)
    c.setStrokeColor(INK)
    for t in range(0,101,5):
        c.line((16+t)*mm,33*mm,(16+t)*mm,(33+(4 if t%10==0 else 2))*mm)
    c.line(16*mm,33*mm,116*mm,33*mm)
    c.drawString(16*mm,26*mm,"0")
    c.drawRightString(116*mm,26*mm,"100 mm")
    c.showPage()
    c.save()
    return out.getvalue()


def archived_tiles(img, doc):
    pdf = make_tiles(img, doc)
    doc["tiles_pdf_sha256"] = sha256(pdf).hexdigest()
    return pdf


def render(src, **settings):
    img=read_image(src)
    doc=plan(img.size, **settings)
    return doc, {"tiles.pdf":archived_tiles(img,doc),"assembly.pdf":make_map(img,doc),
                 "manifest.json":(json.dumps(doc,indent=2)+"\n").encode()}


def main():
    p=argparse.ArgumentParser(description="Impose PNG or JPEG at actual size onto printable sheets.")
    p.add_argument("image", type=Path)
    p.add_argument("--width",required=True,help="finished width in millimetres")
    p.add_argument("--paper",choices=PAPER,default="A4")
    p.add_argument("--custom",nargs=2,metavar=("WIDTH","HEIGHT"),help="custom sheet dimensions in mm")
    p.add_argument("--margins",nargs=4,default=[8]*4,metavar=("LEFT","TOP","RIGHT","BOTTOM"))
    p.add_argument("--overlap",default="12")
    p.add_argument("--orientation",choices=("auto","portrait","landscape"),default="auto")
    p.add_argument("--out",required=True,type=Path,help="new output directory")
    a=p.parse_args()
    try:
        if a.out.exists():
            raise ValueError("Choose a new output directory.")
        doc, files=render(a.image,width=a.width,paper=a.custom or a.paper,margins=a.margins,
                          overlap=a.overlap,orientation=a.orientation)
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.out.parent) as stage:
            ready=Path(stage)/"bundle"
            ready.mkdir()
            for name,data in files.items():
                (ready/name).write_bytes(data)
            ready.rename(a.out)
        print(f"{len(doc['tiles'])} sheets ({doc['columns']} columns × {doc['rows']} rows), {doc['orientation']}. {a.out}")
    except (ValueError,OSError,Image.DecompressionBombError) as error:
        p.exit(2,f"poster: {error}\n")

if __name__=="__main__":
    main()

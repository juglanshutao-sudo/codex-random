"""Vector workshop sheets and a rendered proof. User geometry is in physical mm."""
from io import BytesIO
from itertools import accumulate

import fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from geometry import rail_layout
from model import PAPERS

INK = "#1c353a"
MUTED = "#486468"
RULE = "#bec8bd"
GOLD = "#ab6549"
CREAM = "#f6f2e8"


def text(c,x,y,value,size=3.3,ink=INK,font="Helvetica",align="left",maxw=None):
    if maxw is not None:
        size = min(size,size*maxw/max(stringWidth(value,font,size),0.001))
    c.saveState()
    c.translate(x,y)
    c.scale(1,-1)
    c.setFillColor(HexColor(ink)); c.setFont(font,size)
    {"left":c.drawString,"center":c.drawCentredString,"right":c.drawRightString}[align](0,0,value)
    c.restoreState()


def rect(c,x,y,w,h,col):
    c.setFillColor(HexColor(col)); c.rect(x,y,w,h,stroke=0,fill=1)


def trace(c,pts,stroke=None,fill=None,width=.21,close=False,dash=()):
    p=c.beginPath()
    p.moveTo(*pts[0])
    for v in pts[1:]:
        p.lineTo(*v)
    if close: p.close()
    c.setDash(dash); c.setLineWidth(width); c.setLineJoin(1)
    if stroke: c.setStrokeColor(HexColor(stroke))
    if fill: c.setFillColor(HexColor(fill))
    c.drawPath(p,stroke=int(bool(stroke)),fill=int(bool(fill)))


def rule(c,x,y,end,col=RULE):
    trace(c,[(x,y),(end,y)],col)


def paper_origin(c,ph):
    c.translate(0,ph*mm); c.scale(mm,-mm)


def bounds(c,x,y,w,h):
    for cx,dx in [(x,-1),(x+w,1)]:
        for cy,dy in [(y,-1),(y+h,1)]:
            trace(c,[(cx+dx,cy),(cx+4*dx,cy)],INK,width=.18)
            trace(c,[(cx,cy+dy),(cx,cy+4*dy)],INK,width=.18)


def card(c,layer,w,h,cut=False):
    """The same clipped vector art paints the printed part and both preview views."""
    pts=lambda points:[(x*w/1000,y*h/1000) for x,y in points]
    hole=pts(layer["hole"])
    p=c.beginPath()
    p.rect(0,0,w,h)
    if hole:
        p.moveTo(*hole[0])
        for v in hole[1:]: p.lineTo(*v)
        p.close()
    c.saveState()
    c.clipPath(p,stroke=0,fill=0,fillMode=0)
    rect(c,0,0,w,h,layer["ink"])
    for a in layer["art"]:
        kind, col = a["type"],a["color"]
        if kind == "line":
            trace(c,pts(a["points"]),col,width=a["weight"]*h/1000)
        elif kind == "polygon":
            trace(c,pts(a["points"]),fill=col,close=True)
        elif kind == "ellipse":
            x1,y1,x2,y2=a["box"]
            c.setFillColor(HexColor(col)); c.ellipse(x1*w/1000,y1*h/1000,x2*w/1000,y2*h/1000,stroke=0,fill=1)
        elif kind == "label":
            x,y=pts([a["at"]])[0]
            text(c,x,y,a["text"],a["size"]*h/1000,col,"Times-Bold","center")
    c.restoreState()
    if cut:
        trace(c,[(0,0),(w,0),(w,h),(0,h)],INK,width=.2,close=True)
        if hole: trace(c,hole,INK,width=.18,close=True)


def scene_view(c,s,x,y,width):
    w,h=s["panel_mm"]
    c.saveState(); c.translate(x,y); c.scale(width/w,width/w)
    depth=list(accumulate(s["gaps_mm"],initial=0))
    for layer,z in reversed(list(zip(s["layers"],depth))):
        k=s["eye_distance_mm"]/(s["eye_distance_mm"]+z)
        c.saveState(); c.translate(w*(1-k)/2,h*(1-k)/2); c.scale(k,k)
        card(c,layer,w,h)
        c.restoreState()
    c.restoreState()


def axon(c,s,x,y,max_w,max_h):
    """Oblique plan projection, with bellows folded outboard of the panel edges."""
    w,h=s["panel_mm"]; flare=s["flare_mm"]
    zs=list(accumulate(s["gaps_mm"],initial=0))
    sx,sy=1.9,-.48
    scale=min(max_w/(w+2*flare+sx*zs[-1]),max_h/(h-sy*zs[-1]))
    c.saveState();c.translate(x+flare*scale,y-sy*zs[-1]*scale);c.scale(scale,scale)
    # Painter's order: each card over its rearward side walls.
    for i in reversed(range(len(zs))):
        z=zs[i]
        if i < len(zs)-1:
            end=zs[i+1]
            for side,sign in [(0,-1),(w,1)]:
                profile=[(side,z),(side+sign*flare,(end+z)/2),(side,end)]
                for (u,d),(v,e),col in [(profile[1],profile[2],"#89765c"),(profile[0],profile[1],"#dfcca4")]:
                    trace(c,[(u+sx*d,sy*d),(v+sx*e,sy*e),(v+sx*e,h+sy*e),(u+sx*d,h+sy*d)],
                          "#736f60",col,.23,True)
        c.saveState(); c.translate(sx*z,sy*z); card(c,s["layers"][i],w,h); c.restoreState()
    c.restoreState()


def titlebar(c,s,pw,section,title,desc):
    text(c,14,13,"TUNNEL  FOLIO",3.7,INK,"Times-Bold")
    text(c,pw-14,13,section,2.9,MUTED,"Courier","right")
    rule(c,14,18,pw-14)
    text(c,14,34,title,9.4,INK,"Times-Roman",maxw=pw-28)
    text(c,14,42,desc,3.3,MUTED,maxw=pw-28)


def footer(c,s,pw,ph,page,total):
    rule(c,14,ph-22,pw-14)
    text(c,14,ph-16,f"{s['title']}   /   {page:02d} of {total:02d}",3,INK,"Times-Italic",maxw=pw-92)
    x=pw-64; y=ph-13
    trace(c,[(x,y),(x+50,y)],INK,width=.25)
    for i in range(6):
        trace(c,[(x+i*10,y-1.4),(x+i*10,y+1)],INK,width=.22)
    text(c,x+25,y-2.6,"50 mm at actual size",2.5,MUTED,"Helvetica","center")


def cross_section(c,s,x,y,maxw,maxh):
    """Plan of the left support, start at front, depth runs right."""
    zs=list(accumulate(s["gaps_mm"],initial=0))
    g,flare=s["fin_mm"],s["flare_mm"]
    scale=min((maxw-9)/zs[-1],(maxh-7)/(g+flare+2))
    base=y+3+g*scale
    pts=[]
    for i,z in enumerate(zs):
        px=x+4+z*scale
        pts.extend([(px,base),(px,base-g*scale),(px,base)])
        trace(c,[(px-.7,base+1),(px-.7,base-(g+2)*scale)],MUTED,width=.65)
        if i<len(zs)-1:
            pts.append((px+(zs[i+1]-z)*scale/2,base+flare*scale))
    trace(c,pts,GOLD,width=.72)
    text(c,x,base+flare*scale+4.5,"P1",2.7,MUTED,"Courier")
    text(c,x+4+zs[-1]*scale,base+flare*scale+4.5,f"P{len(zs)}",2.7,MUTED,"Courier","center")


def guide(c,s,pw,ph,report):
    titlebar(c,s,pw,"BINDING NOTES",s["title"],s["subtitle"])
    w,h=s["panel_mm"]
    axon(c,s,15,50,pw*.48,62)
    x=pw*.57
    text(c,x,59,"OPEN AT DISPLAY",2.8,MUTED,"Courier")
    text(c,x,70,f"{w:g} x {h:g} mm",6.2,INK,"Times-Roman")
    text(c,x,78,"Trimmed panel size",3,MUTED)
    text(c,x,91,f"{sum(s['gaps_mm']):g} mm",6.2,INK,"Times-Roman")
    text(c,x,99,"Front to back, nominal",3,MUTED)
    text(c,x,107,f"Open width {report['open_width_mm']:g} mm with rails",3,MUTED)
    rule(c,14,119,pw-14)
    text(c,14,129,"Fold & assemble",7,INK,"Times-Roman")
    lines=[
        ("01","Print at 100% / Actual size. Measure the 50 mm bar before cutting."),
        ("02","Use cover-weight stock for cards and flexible text-weight paper for the two rails."),
        ("03","Cut each window on its inner contour, then trim all outside edges at the corner ticks."),
        ("04","Score the marked rail lines. Fold from the printed side using each sheet's M/V key."),
        ("05","Pinch each pair of tinted strips into a doubled fin. Glue the contacting faces together."),
        ("06","Lay the rails as mirror images. Fins point inward, accordion elbows bow outward."),
        ("07","Seat both side edges of each card at the matching fin roots. Keep artwork toward P1."),
        ("08","Glue the rear face of each card to both fins. Align tops, work from back to front."),
        ("09","Align the cards on the station gauges (last page) while drying. Check the view through P1.")]
    for i,(n,line) in enumerate(lines):
        text(c,14,139+i*6.2,n,2.7,GOLD,"Courier")
        text(c,22,139+i*6.2,line,3.15,INK,maxw=pw-37)
    rule(c,14,198,pw-14)
    text(c,14,209,"Left rail, seen from above",5.0,INK,"Times-Italic")
    text(c,14,216,"Copper = folded strip     Grey = panel edge",2.8,MUTED)
    cross_section(c,s,15,222,pw*.43,25)
    x=pw*.55
    text(c,x,210,"PANEL PLANES  /  MM",2.8,MUTED,"Courier")
    z=report["stations_mm"]
    for start in range(0,len(z),4):
        text(c,x,220+(start//4)*8,"   ".join(f"P{i+1}  {z[i]:g}" for i in range(start,min(start+4,len(z)))),
             3.1,INK,maxw=pw-x-14)
    text(c,x,249,"Test-fit on scrap before gluing.",2.9,MUTED,maxw=pw-x-14)


def panel_page(c,s,i,pw,ph):
    layer=s["layers"][i]; w,h=s["panel_mm"]
    z=sum(s["gaps_mm"][:i])
    titlebar(c,s,pw,f"CARD  /  P{i+1:02d}",layer["name"],f"Finished card  {w:g} x {h:g} mm     /     Station  {z:g} mm from the front")
    x,y=(pw-w)/2,57
    bounds(c,x,y,w,h)
    c.saveState(); c.translate(x,y); card(c,layer,w,h,True); c.restoreState()
    if layer["hole"]:
        caption="Cut out the white window. Keep the coloured silhouette attached to its frame."
    else: caption="Leave this backing card solid. The printed artwork faces the front opening."
    text(c,14,y+h+13,caption,3.15,INK,maxw=pw-28)
    rule(c,14,ph-55,pw-14)
    text(c,14,ph-46,"ASSEMBLY",2.8,MUTED,"Courier")
    text(c,14,ph-37,f"Glue the reverse left and right margins to fin P{i+1} on the matching rails.",3.2,INK,maxw=pw-28)
    text(c,14,ph-31,f"Fin overlap  {s['fin_mm']:g} mm per side. Trim after cutting the interior.",2.95,MUTED)


def rail_page(c,s,side,pw,ph):
    fins,webs,folds,length=rail_layout(s["gaps_mm"],s["flare_mm"],s["fin_mm"])
    w,h=s["panel_mm"]
    titlebar(c,s,pw,f"BINDING  /  {side.upper()}",side+" concertina",
             f"One continuous strip  {length:.2f} x {h:g} mm    /    Front at left of this sheet")
    x,y=(pw-length)/2,57
    c.saveState();c.translate(x,y)
    rect(c,0,0,length,h,"#faf8ef")
    for i,(a,b) in enumerate(fins):
        rect(c,a,0,b-a,h,"#ecdac4")
        text(c,(a+b)/2,-2.5,f"P{i+1}",2.5,INK,"Courier","center",maxw=b-a)
        # Repeated indices remain on the strip after cutting.
        c.saveState();c.translate(a+(b-a)/4,h*.5);c.rotate(-90)
        text(c,0,0,f"P{i+1}  FIN",2.5,INK,"Courier-Bold","center",maxw=h-4)
        c.restoreState()
    for a,kind in folds:
        is_mountain=(kind=="pinch") == (side=="Left")
        trace(c,[(a,0),(a,h)],GOLD if is_mountain else MUTED,width=.24,
              dash=[2,.7,.35,.7] if is_mountain else [.85,.8])
    trace(c,[(0,0),(length,0),(length,h),(0,h)],INK,width=.23,close=True)
    c.restoreState(); bounds(c,x,y,length,h)
    text(c,14,y+h+12,"Read folds with this printed side facing you. Mountain = ridge toward you.",3.1,INK,maxw=pw-28)
    for j,(col,dash,key) in enumerate([(GOLD,[2,.7,.35,.7],"M  Mountain"),(MUTED,[.85,.8],"V  Valley")]):
        xx=15+52*j
        trace(c,[(xx,y+h+20),(xx+12,y+h+20)],col,width=.4,dash=dash)
        text(c,xx+16,y+h+21,key,3.1,INK)
    rule(c,14,ph-55,pw-14)
    text(c,14,ph-46,"DRY FIT",2.8,MUTED,"Courier")
    text(c,14,ph-37,"Double each tinted fin back onto itself. Leave all pale connecting webs free to open.",3.2,INK,maxw=pw-28)
    text(c,14,ph-31,"The P1 edge sits at the front. Match labels across sides before gluing a panel.",2.95,MUTED,maxw=pw-28)


def station_gauges(c,s,pw,ph,stations):
    """Two removable bench scales. Equal physical distances are preserved in PDF space."""
    titlebar(c,s,pw,"ASSEMBLY TOOL  /  1:1","Paired station gauges",
             "Cut two strips. Station lines set the open depth at both ends of each panel.")
    pad = 8
    height = 18
    length = stations[-1]+2*pad
    x = (pw-length)/2
    for side,y in [("LEFT",63),("RIGHT",101)]:
        text(c,x,y-6,f"{side}   /   FRONT AT P1",2.7,MUTED,"Courier")
        rect(c,x,y,length,height,"#f6f1e6")
        for i,z in enumerate(stations):
            px=x+pad+z
            trace(c,[(px,y),(px,y+height)],GOLD,width=.18)
            adjacent = s["gaps_mm"][max(0,i-1):min(len(stations)-1,i+1)]
            if min(adjacent) >= 8:
                rect(c,px-3.5,y+6.5,7,5,"#f6f1e6")
                text(c,px,y+10.3,f"P{i+1}",3.2,INK,"Courier-Bold","center")
            else:
                # Alternate label positions for crowded 2 mm stations.
                c.saveState()
                c.translate(px-.65,y+(6 if i%2==0 else 14))
                c.rotate(-90)
                text(c,0,0,f"P{i+1}",2.15,INK,"Courier-Bold","center")
                c.restoreState()
        trace(c,[(x,y),(x+length,y),(x+length,y+height),(x,y+height)],INK,width=.2,close=True)
        bounds(c,x,y,length,height)
    rule(c,14,132,pw-14)
    text(c,14,143,"On the workbench",6.8,INK,"Times-Roman")
    for j,step in enumerate([
        "Trim the two outside rectangles. Keep the copper station lines intact.",
        "Lay the gauges parallel under the two sides of the book. Align both P1 lines with a straightedge.",
        "Set the front face of each card over the same numbered line on both gauges to keep it square.",
        "Check the final view and let the glue dry. Slide the loose gauges out sideways."]):
        text(c,14,153+6.5*j,f"{j+1:02}",2.7,GOLD,"Courier")
        text(c,22,153+6.5*j,step,3.15,INK,maxw=pw-36)
    rule(c,14,181,pw-14)
    text(c,14,191,"Station schedule",5.6,INK,"Times-Italic")
    for col,start in enumerate(range(0,len(stations),6)):
        xx=14+col*(pw-28)/2
        text(c,xx,199,"CARD",2.6,MUTED,"Courier")
        text(c,xx+18,199,"FROM P1",2.6,MUTED,"Courier")
        text(c,xx+42,199,"GAP BEFORE",2.6,MUTED,"Courier")
        for row,z in enumerate(stations[start:start+6]):
            i=start+row; yy=207+6*row
            text(c,xx,yy,f"P{i+1}",3.1,INK,"Courier")
            text(c,xx+18,yy,f"{z:g} mm",3.1,INK)
            text(c,xx+42,yy,"-" if i==0 else f"{s['gaps_mm'][i-1]:g} mm",3.1,INK)
    text(c,14,ph-29,"Measure the 50 mm bar below before using the gauges.",3,MUTED)


def make_kit(s,paper,report,path):
    pw,ph=PAPERS[paper]
    c=Canvas(str(path),pagesize=(pw*mm,ph*mm),invariant=1,pageCompression=1)
    c.setTitle(s["title"]+" | Tunnel Folio print kit")
    total=len(s["layers"])+4
    for page in range(total):
        paper_origin(c,ph)
        if page == 0: guide(c,s,pw,ph,report)
        elif page <= len(s["layers"]): panel_page(c,s,page-1,pw,ph)
        elif page==total-1: station_gauges(c,s,pw,ph,report["stations_mm"])
        else: rail_page(c,s,"Left" if page==total-3 else "Right",pw,ph)
        footer(c,s,pw,ph,page+1,total)
        c.showPage()
    c.save()


def proof(s,report,path):
    buf=BytesIO()
    pw,ph=276,165
    c=Canvas(buf,pagesize=(pw*mm,ph*mm),invariant=1)
    paper_origin(c,ph)
    rect(c,0,0,pw,ph,CREAM)
    text(c,10,10,"T U N N E L   F O L I O",3,INK,"Helvetica-Bold")
    text(c,pw-10,10,"ASSEMBLY PROOF",2.8,MUTED,"Courier","right")
    rule(c,10,14,pw-10)
    text(c,10,30,s["title"],12,INK,"Times-Roman",maxw=154)
    text(c,pw-10,29,s["subtitle"],4.8,MUTED,"Times-Italic","right",maxw=96)
    w,h=s["panel_mm"]
    fit=min(160/w,110/h)
    ww,hh=w*fit,h*fit
    x,y=10+(160-ww)/2,37+(110-hh)/2
    rect(c,x+1.1,y+1.3,ww,hh,"#cfc9b7")
    scene_view(c,s,x,y,ww)
    text(c,180,45,"01   THE OPEN BOOK",2.8,MUTED,"Courier")
    axon(c,s,179,53,85,60)
    rule(c,180,117,265)
    text(c,180,126,"Layer registration",5.1,INK,"Times-Italic")
    text(c,180,135," / ".join(f"{z:g}" for z in report["stations_mm"])+" mm",3.5,INK,maxw=84)
    text(c,180,142,"Measured from the front card",2.9,MUTED)
    rule(c,10,152,pw-10)
    text(c,10,159,f"Front elevation   /   eye distance {s['eye_distance_mm']:g} mm",3.1,MUTED)
    text(c,pw-10,159,f"{len(s['layers'])} cards    +    2 folded rails",3.1,MUTED,"Courier","right")
    c.showPage();c.save()
    with fitz.open(stream=buf.getvalue(),filetype="pdf") as d:
        d[0].get_pixmap(matrix=fitz.Matrix(1.9,1.9),alpha=False).save(str(path))

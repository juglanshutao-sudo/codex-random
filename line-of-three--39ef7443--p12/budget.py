"""Conservative inverse precision budget derived from the serialized scales."""
import math
from decimal import Decimal, ROUND_FLOOR
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from artwork import ACCENT, INK, LINE, MONO, MUTED, PAPER, SANS, SERIF, el, fit, line, rect, save, text
from lettering import exact
from reread import N, Plate


def minimum_scale_slope(ruler, low, high):
    """Lower bound in mm per output unit over the full expanded value band."""
    slopes=[]
    for (a,p,_),(b,q,_) in zip(ruler.rows,ruler.rows[1:]):
        lo,hi=max(low,a),min(high,b)
        if lo>=hi:
            continue
        if ruler.kind=="log":
            natural_span=math.log1p((b-a)/a)
            derivative=1/hi
        elif ruler.kind=="reciprocal":
            natural_span=abs((b-a)/(a*b))
            derivative=1/max(abs(lo),abs(hi))**2
        else:
            natural_span=b-a
            derivative=1
        slopes.append(abs(q-p)*derivative/natural_span)
    if not slopes:
        raise ValueError("target is too small for this numeric scale")
    return min(slopes)


def inverse_budget(plate, low, high, target):
    """Bound all continuous placements in the requested, reachable C range."""
    a,b,c=(plate.rulers[r] for r in "ABC")
    if not all(map(math.isfinite,(low,high,target))) or not low<high or not 0<target<=1e7:
        raise ValueError("require finite increasing range and target in (0, 10000000]")
    if low<c.values[0] or high>c.values[-1]:
        raise ValueError("requested range is outside the printed C scale")
    wb=(c.x-a.x)/(b.x-a.x)
    wa=1-wb
    ymin,ymax=sorted((c.y(low),c.y(high)))
    if (ymin < wa*a.ys[0]+wb*b.ys[0]-1e-8 or
        ymax > wa*a.ys[-1]+wb*b.ys[-1]+1e-8):
        raise ValueError("requested C range includes readings unreachable from A and B")
    extended=[max(c.values[0],low-target),min(c.values[-1],high+target)]
    slope=minimum_scale_slope(c,*extended)
    clearance=max(0,min(ymin-c.ys[0],c.ys[-1]-ymax))
    travel=max(0,min(target*slope,clearance)-2e-8)
    da,db=plate.err
    used=wa*da+wb*db
    def remaining(fixed,weight):
        return (travel-fixed)/weight if travel>=fixed else None
    return dict(range=[low,high],target_abs=target,expanded_range=extended,
                axis_weights=[wa,wb],min_mm_per_unit=slope,
                nearest_end_mm=clearance,allowed_middle_mm=travel,
                limiting_factor="page edge" if clearance<=target*slope else "scale spacing",
                declared_contact_mm=[da,db],declared_middle_mm=used,
                certified=used<=travel,signed_margin_mm=travel-used,
                allowed_A_with_declared_B_mm=remaining(wb*db,wa),
                allowed_B_with_declared_A_mm=remaining(wa*da,wb))


def floor_mm(v):
    if v is None:
        return "infeasible"
    v=Decimal(str(v))
    quantum=Decimal(1).scaleb(min(-3,v.adjusted()-3)) if v else Decimal(".001")
    return format(v.quantize(quantum,rounding=ROUND_FLOOR).normalize(),"f")


def draw_card(result, title, unit, output):
    r=ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"210mm","height":"297mm",
                         "viewBox":"0 0 210 297"})
    el(r,"title").text="Contact budget / "+title
    rect(r,0,0,210,297,PAPER)
    text(r,13,14,"LINE OF THREE",3.4,MONO,ACCENT,letter_spacing=.5,font_weight="bold")
    text(r,197,14,"PRESS CONTROL  /  1 OF 1",2.9,MONO,MUTED,"end")
    line(r,13,19,197,19,INK,.4)
    text(r,13,35,"Contact budget",10,SERIF)
    lo,hi=map(exact,result["range"])
    label=f"{title}   /   C = {lo} to {hi} {unit}"
    text(r,13,44,label,fit(label,182,3.6),SANS,MUTED)
    rect(r,13,52,184,37,"#e8eee5")
    text(r,17,60,"CERTIFIED MIDDLE-AXIS ALLOWANCE",2.9,MONO,ACCENT)
    limit=floor_mm(result["allowed_middle_mm"])+" mm"
    text(r,17,76,limit,fit(limit,81,10),SERIF,ACCENT)
    text(r,17,84,"Rounded down for use at the bench.",3,SANS,MUTED)
    state="Within budget" if result["certified"] else "Outside budget"
    text(r,115,66,state,4.8,SERIF)
    text(r,115,74,"Required accuracy",3,SANS,MUTED)
    target="±"+exact(result["target_abs"])+" "+unit
    text(r,115,81,target,fit(target,75,4),MONO)
    text(r,13,101,"Pairing the two contacts",6,SERIF)
    text(r,13,108,"The tinted area contains the certified pairs. The dot is your declared pair.",3.2,SANS,MUTED)
    wa,wb=result["axis_weights"]
    da,db=result["declared_contact_mm"]
    budget=result["allowed_middle_mm"]
    xcap,ycap=budget/wa,budget/wb
    xmax=max(xcap,da,0.001)*1.15
    ymax=max(ycap,db,0.001)*1.15
    x0,y0=29,177
    x=lambda n:x0+81*n/xmax
    y=lambda n:y0-53*n/ymax
    el(r,"polygon",points=f"{x0},{y0} {x(xcap)},{y0} {x0},{y(ycap)}",fill="#d6e6d9")
    line(r,x0,y0,x(1.04*xmax),y0,INK,.35)
    line(r,x0,y0,x0,y(1.04*ymax),INK,.35)
    line(r,x0,y(ycap),x(xcap),y0,ACCENT,.48)
    text(r,x0-2,y0+4,"0",2.7,MONO,INK,"end")
    if budget>0:
        text(r,x(xcap),y0+5,floor_mm(xcap),2.7,MONO,MUTED,"middle")
        text(r,x0-2,y(ycap)+1,floor_mm(ycap),2.7,MONO,MUTED,"end")
    text(r,28,117,"B (mm)",3,MONO)
    text(r,114,185,"A (mm)",3,MONO,INK,"end")
    el(r,"circle",id="declared-pair",cx=x(da),cy=y(db),r=1.4,fill="#a1482b",stroke=INK,stroke_width=.25)
    text(r,125,126,"Declared contacts",4.3,SERIF)
    axes=f"A  {exact(da)} mm"
    text(r,125,135,axes,fit(axes,69,3.4),MONO)
    axes=f"B  {exact(db)} mm"
    text(r,125,142,axes,fit(axes,69,3.4),MONO)
    text(r,125,156,"If B stays fixed",4.3,SERIF)
    amt=result["allowed_A_with_declared_B_mm"]
    message="No feasible A" if amt is None else f"A ≤ {floor_mm(amt)} mm"
    text(r,125,164,message,fit(message,70,3.2),MONO,ACCENT)
    text(r,125,175,"If A stays fixed",4.3,SERIF)
    amt=result["allowed_B_with_declared_A_mm"]
    message="No feasible B" if amt is None else f"B ≤ {floor_mm(amt)} mm"
    text(r,125,183,message,fit(message,70,3.2),MONO,ACCENT)
    line(r,13,194,197,194,INK,.4)
    text(r,13,205,"Paper check",5.8,SERIF)
    text(r,13,214,"Measure both bars centre to centre on the printed sheet at 100% scale.",3.2)
    text(r,13,220,"Record the measured lengths. A distorted copy needs a new print.",3.2)
    line(r,19,240,119,240,INK,.4,id="horizontal-check")
    for x1 in (19,119):
        line(r,x1,237,x1,243,INK,.35)
    text(r,69,248,"100 mm",3,MONO,INK,"middle")
    line(r,163,229,163,249,INK,.4,id="vertical-check")
    for y1 in (229,249):
        line(r,160,y1,166,y1,INK,.35)
    text(r,170,240,"20 mm",3,MONO)
    for x1,name in ((13,"Horizontal"),(110,"Vertical")):
        text(r,x1,266,name,3.1)
        line(r,x1+24,266,x1+61,266,LINE,.32)
        text(r,x1+64,266,"mm",3,MONO)
    line(r,13,278,197,278,INK,.3)
    text(r,13,286,"CONTINUOUS INTERPOLATION  /  AXIAL CONTACT ERROR",2.6,MONO,MUTED)
    save(r,output)


def issue(path,low,high,target,dest):
    plate=Plate(path)
    result=inverse_budget(plate,low,high,target)
    xml=ET.parse(path)
    title=(xml.findtext(N+"title") or "").removesuffix(" / Alignment chart")
    if not title:
        raise ValueError("missing printed plate title")
    header=next((n.text for n in xml.iter(N+"text") if (n.text or "").startswith("C / ")),None)
    if not header:
        raise ValueError("missing printed output unit")
    result.update(title=title,unit=header[4:])
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    draw_card(result,title,result["unit"],dest/"budget.svg")
    (dest/"budget.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    return result

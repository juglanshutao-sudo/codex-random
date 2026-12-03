"""Press-ready vector plates. SVG user units are millimetres."""
import xml.etree.ElementTree as ET
from model import ticks
from lettering import exact

INK, ACCENT, MUTED, LINE, PAPER = "#202925", "#13594c", "#4e6159", "#a7b2a8", "#faf9f1"
SERIF, SANS, MONO = "DejaVu Serif,serif", "DejaVu Sans,sans-serif", "DejaVu Sans Mono,monospace"


def el(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_","-"):str(v) for k,v in attrs.items()})


def text(parent, x, y, value, size=3.3, family=SANS, color=INK, align="start", **other):
    node = el(parent, "text", x=x, y=y, fill=color, font_family=family, font_size=size,
              text_anchor=align, **other)
    node.text = value
    return node


def line(parent, x, y, xx, yy, color=LINE, thick=.24, **attrs):
    return el(parent, "line", x1=f"{x:.8f}", y1=f"{y:.8f}", x2=f"{xx:.8f}", y2=f"{yy:.8f}",
              stroke=color, stroke_width=thick, **attrs)


def rect(parent, x,y,w,h,color):
    return el(parent,"rect",x=x,y=y,width=w,height=h,fill=color)


def fit(value, width, size):
    # Conservative em advance for printable non-Latin input.
    weight = sum(1.05 if ord(c)>127 else .78 for c in value)
    return min(size,width/max(weight,1))



def header(e, second=False):
    w,h=e.width,e.height
    root=ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg",
                    "width":f"{w:g}mm","height":f"{h:g}mm","viewBox":f"0 0 {w:g} {h:g}",
                    "data-error-a":str(e.errors[0]),"data-error-b":str(e.errors[1])})
    el(root,"title").text=e.title+(" / Practice sheet" if second else " / Alignment chart")
    rect(root,0,0,w,h,PAPER)
    for i in range(3):
        line(root,12+i*2.3,8.5,12+i*2.3,15.7,ACCENT,.65)
    line(root,11,15,17.8,8.5,ACCENT,.5)
    text(root,21,13.6,"LINE OF THREE",3.5,MONO,ACCENT,letter_spacing=.48,font_weight="bold")
    text(root,w-12,13.6,"PROOF CARD   2/2" if second else "FIELD PLATE   1/2",2.9,MONO,MUTED,"end")
    line(root,12,19,w-12,19,INK,.4)
    title="Ruler practice" if second else e.title
    text(root,12,35,title,fit(title,w-24,11),SERIF)
    note=e.title if second else e.note
    text(root,12,44,note,fit(note,w-25,3.4),SANS,MUTED)
    return root


def calibration(root,e):
    y=e.height-12
    line(root,13,y,113,y,INK,.42,id="calibration-100mm")
    for i in range(11):
        line(root,13+10*i,y,13+10*i,y-(3 if i%5==0 else 1.5),INK,.35)
    text(root,13,y+5,"0",2.8,MONO)
    text(root,113,y+5,"100 mm",2.8,MONO,INK,"end")
    text(root,e.width-12,y,"ACTUAL SIZE",2.9,MONO,ACCENT,"end")
    text(root,e.width-12,y+5,"100%  /  1:1",2.8,MONO,MUTED,"end")


def save(root,path):
    ET.indent(root,space="  ")
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)


def make_plate(layout,path):
    e=layout.e
    r=header(e)
    rect(r,12,49,e.width-24,11,"#e8eee5")
    text(r,15,56,"RULE",2.8,MONO,ACCENT)
    text(r,29,56.3,e.formula,fit(e.formula,e.width-46,4),SERIF)
    marks={}
    for role in "ACB":
        axis=e.axes[role]
        x=layout.x[role]
        col=ACCENT if role=="C" else INK
        unit=axis.unit
        text(r,x,67,f"{role} / {unit}",fit(unit,24,3.0),MONO,col,"middle",font_weight="bold")
        text(r,x,73,axis.name,fit(axis.name,min(42, min(layout.t,1-layout.t)*(e.width-56)-1),3.4),SANS,col,"middle")
        g=el(r,"g",id="ruler-"+role,data_kind=axis.kind)
        y0,y1=layout.y(role,axis.low),layout.y(role,axis.high)
        line(g,x,y0,x,y1,col,.48 if role=="C" else .34)
        marks[role]=[]
        for val,y,labeled in sorted(ticks(layout,role),key=lambda item:item[1]):
            side=-1 if role=="A" else 1
            line(g,x,y,x+side*(2.5 if labeled else 1.3),y,col,.32 if labeled else .22,
                 data_value=repr(val),data_labeled=str(int(labeled)))
            if labeled:
                label=exact(val)
                text(g,x+side*3.5,y+1,label,fit(label,21,2.9),MONO,col,"end" if side<0 else "start")
            marks[role].append([val,y,labeled])
    line(r,12,e.height-53,e.width-12,e.height-53,INK,.4)
    text(r,12,e.height-45,"Reading the plate",5.2,SERIF)
    instructions=["1   Seat the straightedge on your values on A and B.",
                  "2   Read where its edge crosses C. A crossing beyond the scale has no reading.",
                  "3   Short marks split the value between adjacent labels equally. Check the 100 mm bar."]
    for i,s in enumerate(instructions):
        text(r,12,e.height-36+5*i,s,fit(s,e.width-25,3.15))
    calibration(r,e)
    save(r,path)
    return marks


def make_card(layout, reads, path, numbers):
    e=layout.e
    r=header(e,True)
    w,h=e.width,e.height
    rect(r,12,50,w-24,36,"#e8eee5")
    # A miniature reproduces the first readable known contact and its actual axis spans.
    sample=max((row for row in reads if row["read"] is not None),
               key=lambda row: abs(row["contact_y_mm"][1]-row["contact_y_mm"][0]),default=None)
    x0=19
    sx=lambda x: x0+41*(x-28)/(w-56)
    sy=lambda y: 57+23*(y-layout.top)/(layout.bottom-layout.top)
    for role in "ACB":
        ax=e.axes[role]
        x=sx(layout.x[role])
        line(r,x,sy(layout.y(role,ax.low)),x,sy(layout.y(role,ax.high)),ACCENT,.55)
        text(r,x,55.5,role,2.5,MONO,ACCENT,"middle")
    if sample:
        p,q=sample["contact_y_mm"]
        line(r,x0,sy(p),x0+41,sy(q),INK,.45)
        el(r,"circle",cx=sx(layout.x["C"]),cy=sy(sample["cross_y_mm"]),r=1,fill=INK)
    text(r,69,61,"Set the two contacts",fit("Set the two contacts",w-84,5),SERIF)
    for i,s in enumerate(["Hold a straightedge on the outside scales.",
                          "Write your centre crossing before checking the key.",
                          "Use a dash when the crossing falls off the ruler."]):
        text(r,69,68+4.8*i,s,fit(s,w-83,3.1),SANS,MUTED)
    text(r,12,99,"Trial readings",6,SERIF)
    cols=[12,26,w*.43,w*.72]
    for i,s in enumerate(["NO.",f"A / {e.axes['A'].unit}",f"B / {e.axes['B'].unit}",f"C / {e.axes['C'].unit}"]):
        text(r,cols[i],109,s,3,MONO,MUTED)
    line(r,12,112,w-12,112,INK,.42)
    row_h=min(14,(h-189)/len(reads))
    for i,row in enumerate(reads):
        y=112+row_h*(i+.72)
        for j,v in enumerate([f"{i+1:02}",exact(row["a"]),exact(row["b"])]):
            text(r,cols[j],y,v,fit(v,cols[j+1]-cols[j]-3,min(3.6,.65*row_h)),MONO)
        line(r,cols[3],y+1,w-14,y+1,LINE,.25)
    y=h-65
    line(r,12,y,w-12,y,INK,.4)
    text(r,12,y+8,"Answer key",4.8,SERIF)
    for i,row in enumerate(reads):
        x=12+(i%4)*(w-23)/4
        answer=numbers.output(row["read"]) if row["read"] is not None else "outside"
        label=f"{i+1:02}   {answer}"
        text(r,x,y+16+6*(i//4),label,fit(label,(w-23)/4-2,3.1),MONO,ACCENT)
    note=f"Contact allowance   A ±{exact(e.errors[0])} mm    B ±{exact(e.errors[1])} mm"
    text(r,12,h-33,note,3,MONO)
    text(r,12,h-27,"See the interval report for partial readings at either end of C.",3,SANS,MUTED)
    calibration(r,e)
    save(r,path)

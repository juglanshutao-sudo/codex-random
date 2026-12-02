"""Set an original botanical bookplate inside the included A5 border."""
import math
from pathlib import Path
import xml.etree.ElementTree as ET

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
HERE = Path(__file__).parent

def el(parent, tag, **attrs):
    return ET.SubElement(parent, "{%s}%s" % (NS,tag), {k.replace("_","-"):str(v) for k,v in attrs.items()})

def text(parent, x, y, words, size, family="DejaVu Sans", **attrs):
    el(parent,"text",x=x,y=y,font_family=family,font_size=size,**attrs).text = words

def line(parent, data, stroke="#283d31", width=.45):
    return el(parent,"path",d=data,stroke=stroke,stroke_width=width,fill="none",stroke_linecap="round",stroke_linejoin="round")

def leaf(parent, x, y, angle, length):
    """A cordate blade, asymmetric base, teeth along both flanks and pinnate veins."""
    g = el(parent,"g", transform=f"translate({x} {y}) rotate({angle}) scale({length/22:.4f})")
    pts=[(0,0)]
    for side, steps in ((1,range(0,37)),(-1,range(36,-1,-1))):
        for i in steps:
            t=i/36
            width=(8.4 if side==1 else 9.2)*(1-t)**.74*(.42+.76*math.sin(math.pi*t**.66))
            if 0<i<36 and i%2:
                width+=.5*math.sin(math.pi*t)**.5
            height=22*t-2.9*math.sin(math.pi*t**.23)*(1-t)
            pts.append((side*width,-height))
    blade=el(g,"polygon",points=" ".join(f"{x:.3f},{y:.3f}" for x,y in pts),fill="#f7f6e9",stroke="#283d31",stroke_width=".38",stroke_linejoin="round")
    line(g,"M0 0 Q.6 -11 0 -22",width=.38)
    for side in (-1,1):
        for level,spread,rise in ((0,6.8,1.9),(2.2,7.5,4.4),(5.5,7,4.2),(8.9,5.5,3.8),(12.3,4.1,3.6),(15.4,2.7,3.2)):
            line(g,f"M.15 {-level} Q{side*spread*.65:.2f} {-level-rise*.26:.2f} {side*spread:.2f} {-level-rise}",width=.23)
    return blade

def compose():
    doc=ET.parse(HERE/"a5/border.svg")
    root=doc.getroot()
    root.find("{%s}title"%NS).text="Tilia cordata · a Knot Margin specimen"
    plate=el(root,"g",id="specimen",fill="#283d31")
    line(plate,"M32 35 H116",width=.28)
    text(plate,32,40,"HORTUS  /  MARGIN STUDIES",2.2,letter_spacing=".42")
    text(plate,116,40,"FOLIO  I",2.2,text_anchor="end",letter_spacing=".32")
    text(plate,31,57,"Tilia",15,"DejaVu Serif")
    text(plate,55,66,"cordata",12,"DejaVu Serif",font_style="italic")
    branch=el(plate,"g")
    line(branch,"M54 144 Q57 136 61 131 Q66 123 70 116 Q74 110 78 102 Q82 95 86 88 Q90 80 92 77",width=.8)
    line(branch,"M61 131 Q55 120 48 115 M70 116 Q82 113 88 109 M78 102 Q72 95 66 92 M86 88 Q95 91 100 88",width=.54)
    leaf(branch,48,115,-35,21)
    leaf(branch,88,109,60,21)
    leaf(branch,66,92,-52,17)
    leaf(branch,100,88,56,12)
    leaf(branch,92,77,13,9)
    line(branch,"M70 116 Q68 126 70 132 Q71 135 72 136 Q74 140 77 142 M70 132 Q81 130 87 133 M72 136 Q70 141 71 145",width=.35)
    for x,y in ((77,142),(87,133),(71,145)):
        for a in range(5):
            rad=2*math.pi*a/5
            el(branch,"ellipse",cx=0,cy=-1.08,rx=.7,ry=1.08,transform=f"translate({x} {y}) rotate({a*72})",
               fill="#f5efdc",stroke="#a24525",stroke_width=".22")
        el(branch,"circle",cx=x,cy=y,r=".53",fill="#a24525")
    line(plate,"M32 155 H116",width=.28)
    text(plate,32,161,"Small-leaved lime",4.3,"DejaVu Serif")
    text(plate,32,167,"BRANCH, LEAF AND INFLORESCENCE",2.05,letter_spacing=".36")
    text(plate,32,175,"Enter the border at the triangle. Trace to the circle.",2.36)
    doc.write(HERE/"folio.svg",encoding="utf-8",xml_declaration=True)

if __name__=="__main__":
    compose()

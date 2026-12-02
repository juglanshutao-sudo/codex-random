"""Fixed-size archival sheets: each bank has room for up to eight relation lanes."""
import unicodedata
from xml.etree import ElementTree as ET


def element(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_","-"):str(v) for k,v in attrs.items()})


def text_at(parent, x, y, value, size=3.3, **attrs):
    node = element(parent, "text", x=x, y=y, font_size=size, **attrs)
    node.text = str(value)
    return node


def fitted_text(parent, x, y, value, size, width, **attrs):
    """Reserve physical column space and keep the complete label on its group."""
    value = str(value)
    def advance(char):
        if unicodedata.combining(char):
            return 0
        if char in " .,:;!|ilI'":
            return .55
        if char in "MW@%#&" or ord(char) > 127:
            return 1.30
        return .94

    units = width / size
    label = value
    if sum(map(advance, value)) > units:
        used = 1.3  # leave room for the ellipsis
        end = 0
        for char in value:
            used += advance(char)
            if used > units:
                break
            end += 1
        label = value[:end] + "…"
    window = element(parent, "svg", x=x, y=y-size*1.3, width=width,
                     height=size*1.8, overflow="hidden")
    element(window, "title").text = value
    return text_at(window, 0, size*1.3, label, size, **attrs)


def paper_files(report):
    source_ids = {k: f"S{i}" for i,k in enumerate(report["sources"],1)}
    for qi,q in enumerate(report["quires"],1):
        nodes = q["materials"]
        row = {n["id"]:i for i,n in enumerate(nodes)}
        page = 0
        for base in range(0,len(nodes),10):
            chunk = nodes[base:base+10]
            last = base + len(chunk) - 1
            visible = [e for e in q["relations"] if row[e["ends"][0]] <= last and row[e["ends"][1]] >= base]
            for bank in range(0,max(1,len(visible)),8):
                page += 1
                svg = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg","viewBox":"0 0 210 297",
                    "width":"210mm","height":"297mm","font-family":"DejaVu Sans, sans-serif","fill":"#202c30"})
                element(svg,"title").text = f"{report['object']} · Quire {q['id']} · Plate {page}"
                element(svg,"desc").text = "Ordered binding positions with attested and proposed material conjugacies."
                element(svg,"rect",x=0,y=0,width=210,height=297,fill="white")
                text_at(svg,14,15,"QUIRE WITNESS   /   COLLATION RECORD",3,font_weight="bold",letter_spacing=".45")
                text_at(svg,196,15,f"{qi:03d}  /  {page:02d}",3,text_anchor="end")
                element(svg,"line",x1=14,y1=19,x2=196,y2=19,stroke="#30434a",stroke_width=".45")
                fitted_text(svg,14,32,report["object"],6,182,font_family="DejaVu Serif, serif")
                fitted_text(svg,14,42,f"Quire {q['id']}   ·   material rows {base+1}–{last+1} of {len(nodes)}",3.5,182)
                text_at(svg,14,53,"PAIRING",2.8,font_weight="bold")
                text_at(svg,74,53,"POSITION",2.8,font_weight="bold")
                text_at(svg,106,53,"FOLIO",2.8,font_weight="bold")
                text_at(svg,141,53,"MATERIAL / SOURCE",2.8,font_weight="bold")
                def y_at(index):
                    return 65 + 15 * (index - base)
                for j,n in enumerate(chunk,base):
                    y = y_at(j)
                    g = element(svg,"g",data_material=n["id"])
                    element(g,"title").text = str(n)
                    element(g,"line",x1=14,y1=y+7,x2=196,y2=y+7,stroke="#dae0e1",stroke_width=".25")
                    fitted_text(g,74,y+1,n["id"],3.2,30)
                    folio = n["folio"]
                    if "absent_folio" in n:
                        folio = "† " + n["absent_folio"]
                    if folio is None:
                        folio = "—" if n["status"] in ("missing","superseded") else "[unnumbered]"
                    fitted_text(g,106,y+1,folio,3.4,33)
                    fitted_text(g,141,y,n["status"]+" / "+(n["remnant"] or n["form"]),3.0,55)
                    fitted_text(g,141,y+4.5,", ".join(source_ids[s] for s in n["sources"]),2.7,55,fill="#4b5c63")
                    element(g,"circle",cx=69,cy=y,r="1.05",stroke="#20363e",
                            fill="white" if n["status"] in ("missing","superseded") else "#20363e")
                edges = visible[bank:bank+8]
                for i,e in enumerate(edges):
                    a,b = e["ends"]
                    above,below = row[a] < base, row[b] > last
                    ya,yb = (57 if above else y_at(row[a])), (y_at(last)+5 if below else y_at(row[b]))
                    x = 17 + i*5.7
                    d = f"M {x if above else 69} {ya} H {x} V {yb} H {x if below else 69}"
                    p = element(svg,"path",d=d,fill="none",stroke="#254653",stroke_width=".55",
                                data_from=a,data_to=b,data_relation=e["id"],data_certainty=e["certainty"])
                    if e["certainty"] == "proposed":
                        p.set("stroke-dasharray","1.5 1.2")
                    if above:
                        element(svg,"path",d=f"M {x-1} {ya+1} l 1 -1 1 1",fill="none",stroke="#254653",stroke_width=".5")
                    if below:
                        element(svg,"path",d=f"M {x-1} {yb-1} l 1 1 1 -1",fill="none",stroke="#254653",stroke_width=".5")
                element(svg,"line",x1=14,y1=209,x2=196,y2=209,stroke="#30434a",stroke_width=".4")
                text_at(svg,14,216,"CONJUGATE MATERIALS",2.8,font_weight="bold",letter_spacing=".3")
                if not edges:
                    text_at(svg,14,226,"No conjugacy recorded for these positions.",3.5)
                for i,e in enumerate(edges):
                    x,y = 14 + 94*(i//4), 225+9*(i%4)
                    ends = " ↔ ".join(e["ends"])
                    fitted_text(svg,x,y,f"{e['id']}   {ends}   {e['certainty']}",3.25,87)
                    fitted_text(svg,x,y+3.7,", ".join(source_ids[s] for s in e["sources"]),2.6,87,fill="#4b5c63")
                text_at(svg,14,265,"Solid line = attested fold     ·     Dashed line = proposed fold",3.3)
                text_at(svg,14,272,"Hollow dot = absent or superseded material     ·     Arrow = line continues",3.1)
                text_at(svg,14,276,"† = catalogue number assigned to absent material",2.9)
                text_at(svg,14,283,"See materials.csv and sources.csv for complete labels and evidence.",3.1)
                yield f"q{qi:03d}-{page:02d}.svg", ET.tostring(svg,encoding="utf-8",xml_declaration=True)


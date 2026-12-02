"""Compile a hand-drawn SVG motif into seven transparent printer's rules."""
import argparse
from dataclasses import dataclass
from html import escape, unescape
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
HEIGHT = 68
PERIOD = 100
PHASE = 28
INK = "#243e35"
PAPER = "#f6f1df"
RUST = "#94523b"
# (horizontal sign, vertical sign, horizontal displacement modulo the period).
I, V, H, G, R = (1,1,0), (-1,1,0), (1,-1,0), (1,-1,50), (-1,-1,0)

@dataclass(frozen=True)
class Group:
    label: str
    generators: tuple
    # Midpoint of the primary impression, then scale in the 100 x 68 unit.
    x: float
    y: float
    scale: float

GROUPS = {
    "p1": Group("Translation", (), 47,34,.76),
    "p11g": Group("Glide", (G,), 25,22,.48),
    "p1m1": Group("Cross mirror", (V,), 25,34,.49),
    "p11m": Group("Spine mirror", (H,), 47,17,.41),
    "p2": Group("Half-turn", (R,), 25,24,.49),
    "p2mg": Group("Mirror + glide", (V,G), 17.5,17,.35),
    "p2mm": Group("Double mirror", (V,H), 24,17,.41),
}

def compose(a,b):
    return (a[0]*b[0], a[1]*b[1], (a[0]*b[2]+a[2])%PERIOD)

def orbit(generators):
    found = {I}
    pending = [I]
    while pending:
        current = pending.pop()
        for op in generators:
            new = compose(op,current)
            if new not in found:
                found.add(new)
                pending.append(new)
    return sorted(found)

def f(value):
    return f"{value:.7f}".rstrip("0").rstrip(".") or "0"

@dataclass(frozen=True)
class Motif:
    title: str
    species: str
    paths: str

# Deliberately small authoring grammar. Convex-hull coordinate limits bound
# every Bezier segment as well as its endpoints, so wrap coverage is finite.
TOKEN = re.compile(r"[MLQCZ]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?")
ARITY = {"M":2, "L":2, "Q":4, "C":6, "Z":0}
def path_data(raw):
    tokens = TOKEN.findall(raw)
    if not tokens or re.sub(r"[\s,]+", "", TOKEN.sub("",raw)):
        raise ValueError("paths require explicit absolute M/L/Q/C/Z commands")
    i = 0
    opened = False
    segments = 0
    parts = []
    while i < len(tokens):
        command = tokens[i]
        if command not in ARITY or (command == "M") == opened:
            raise ValueError("each filled subpath must begin with M and close with Z")
        amount = ARITY[command]
        args = tokens[i+1:i+1+amount]
        if len(args) != amount or any(v in ARITY for v in args):
            raise ValueError(f"wrong number of coordinates for {command}")
        coords = list(map(float,args))
        if any(not 0 <= v <= (80 if j%2 else 100) for j,v in enumerate(coords)):
            raise ValueError("all coordinates must be inside viewBox 0 0 100 80")
        if command == "M":
            opened,segments = True,0
        elif command == "Z":
            if not segments:
                raise ValueError("empty path")
            opened = False
        else:
            segments += 1
        parts += [command,*args]
        i += amount+1
    if opened:
        raise ValueError("unclosed filled subpath")
    return " ".join(parts)

def read_motif(path):
    source = path.read_bytes()
    if len(source)>200000:
        raise ValueError("motif exceeds 200 KB")
    root = ET.fromstring(source)
    if root.tag != f"{{{SVG}}}svg" or set(root.attrib) != {"viewBox"} or root.get("viewBox").split() != ["0","0","100","80"]:
        raise ValueError("expected SVG with viewBox='0 0 100 80'")
    metadata = {}
    paths = []
    for element in root:
        if not element.tag.startswith(f"{{{SVG}}}"):
            raise ValueError("use SVG namespace for element names")
        tag = element.tag.removeprefix(f"{{{SVG}}}")
        if len(element):
            raise ValueError("use direct SVG children")
        if tag in ("title","desc") and tag not in metadata and not element.attrib:
            value = (element.text or "").strip()
            if not 1 <= len(value) <= (20 if tag=="title" else 36):
                raise ValueError("title needs 1–20 characters; desc needs 1–36")
            metadata[tag] = escape(value)
        elif tag == "path" and set(element.attrib) == {"d","fill"}:
            color = element.get("fill")
            if not re.fullmatch(r"#[a-fA-F0-9]{6}",color):
                raise ValueError("paths need six-digit hex fills")
            paths.append(f'<path fill="{color}" d="{path_data(element.get("d"))}"/>')
        else:
            raise ValueError("use title, desc and filled vector paths only")
    if set(metadata) != {"title","desc"} or not paths:
        raise ValueError("provide title, desc and at least one filled path")
    return Motif(metadata["title"],metadata["desc"],"\n".join(paths))

def wrap(width,height,view_width,view_height,body):
    return (f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}" width="{f(width)}mm" '
            f'height="{f(height)}mm" viewBox="0 0 {f(view_width)} {f(view_height)}">\n{body}\n</svg>\n')

def use(transform):
    return f'<use xlink:href="#motif" transform="{transform}"/>'

def definition(motif):
    return f'<defs><g id="motif">{motif.paths}</g></defs>'

def impressions(group,length):
    copies = []
    for sx,sy,delta in orbit(group.generators):
        cx = (sx*group.x+delta+PHASE)%PERIOD
        cy = HEIGHT/2 + sy*(group.y-HEIGHT/2)
        scale = group.scale
        radius = scale*50
        first = math.ceil((-radius-cx)/PERIOD)
        last = math.floor((length+radius-cx)/PERIOD)
        for n in range(first,last+1):
            x = cx + n*PERIOD - sx*radius
            y = cy - sy*scale*40
            copies.append(use(f'matrix({f(sx*scale)} 0 0 {f(sy*scale)} {f(x)} {f(y)})'))
    return "\n".join(copies)

def strip(motif,key,pitch,length):
    width = PERIOD*length/pitch
    body = (f'<title>{motif.title} · {key}</title>\n{definition(motif)}\n'
            f'<clipPath id="trim"><rect width="{f(width)}" height="{HEIGHT}"/></clipPath>\n'
            f'<g clip-path="url(#trim)">{impressions(GROUPS[key],width)}</g>')
    return wrap(length,pitch*HEIGHT/PERIOD,width,HEIGHT,body)

def label(x,y,value,size,*,family="sans-serif",color=INK,extra=""):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" font-size="{size}" {extra}>{value}</text>'

def heading_lines(text, width, max_size, min_size):
    """Reserve a full wide-glyph advance, splitting long metadata at spaces."""
    raw = unescape(text)
    # A 1.3-em reserve covers tested Latin, CJK and accented wide glyphs.
    capacity = max(1, int(width / (min_size * 1.3)))
    def advance(line):
        # Wide capitals and non-Latin fallback glyphs receive extra room.
        return sum(1.3 if (ord(c)>127 or c in "WMwm") else .98 for c in line)
    if advance(raw)*min_size <= width:
        lines = [raw]
    else:
        cut = raw.rfind(" ", 1, capacity + 1)
        if cut <= 0 or len(raw) - cut > capacity:
            cut = (len(raw) + 1) // 2
        lines = [raw[:cut].rstrip(), raw[cut:].lstrip()]
    size = min(max_size, width / max(map(advance,lines)))
    return [escape(line) for line in lines], size

def fitted_label(text, tag, x, baseline, width, maximum, minimum, italic=False):
    lines,size = heading_lines(text,width,maximum,minimum)
    leading = size * 1.12
    style = 'font-style="italic"' if italic else ""
    return "\n".join(label(x, f(baseline-leading*(len(lines)-i-1)), line, f(size),
                           family="serif",extra=f'id="{tag}-{i+1}" {style}')
                     for i,line in enumerate(lines))

def catalogue(motif,pitch):
    el = [f'<title>{motif.title} · Orchard rules</title>',definition(motif),
          f'<rect width="840" height="1188" fill="{PAPER}"/>',
          f'<path d="M48 44H792 M48 305H792 M48 1109H792" stroke="{INK}" stroke-width="2"/>',
          label(48,34,"FIELD ORNAMENTS  /  THE ORCHARD",11,extra='letter-spacing="1.9"'),
          label(792,34,"PRINTER’S SPECIMEN",11,extra='text-anchor="end" letter-spacing="1.9"'),
          label(48,89,"An alphabet of borders",20,family="serif",color=RUST,extra='font-style="italic"'),
          fitted_label(motif.title,"title",43,183,480,79,42),
          fitted_label(motif.species,"species",50,244,475,23,18,italic=True),
          label(50,276,"SEVEN FRIEZE GROUPS",10,extra='letter-spacing="2.1"'),
          '<rect id="portrait" x="551" y="65" width="241" height="220" fill="#e5e1c8"/>',
          '<ellipse cx="671.5" cy="175" rx="97" ry="91" fill="none" stroke="#b9bba1"/>',
          use("translate(569 96) scale(2.06)"),
          label(48,336,"OPERATION",10,extra='letter-spacing="1.6"'),
          label(249,336,"PRINTED RULE",10,extra='letter-spacing="1.6"'),
          label(792,336,f"{f(pitch)} MM PITCH",10,extra='text-anchor="end" letter-spacing="1.6"')]
    rule_width = 543
    # The strip on an A4 plate is a physical-size excerpt. Large pitches
    # need more height, so print a reduced, explicitly labeled specimen.
    scale = min(pitch*4/PERIOD, .98)
    ratio = scale/(pitch*4/PERIOD)
    for index,(key,group) in enumerate(GROUPS.items()):
        top = 352 + index*107
        cy = top + 51
        el += [f'<path d="M48 {top}H792" fill="none" stroke="#bbbcaa"/>',
               label(48,cy-4,group.label,22,family="serif"),
               label(49,cy+20,key,13,family="monospace",color=RUST),
               f'<clipPath id="row{index}"><rect x="249" y="{top}" width="{rule_width}" height="105"/></clipPath>',
               f'<g clip-path="url(#row{index})"><g transform="translate(249 {f(cy-HEIGHT*scale/2)}) scale({f(scale)})">{impressions(group,rule_width/scale)}</g></g>']
    el += [label(48,1140,"FOLIO RHYTHM",12,extra='letter-spacing="1.8"'),
           label(48,1161,f"Rule samples at {f(round(100*ratio,1))}%  /  A4",12),
           '<path d="M712 1140v6h80v-6" fill="none" stroke="#243e35" stroke-width="1.3"/>',
           label(752,1163,"20 mm",11,extra='text-anchor="middle"')]
    return wrap(210,297,840,1188,"\n".join(el))

# Draw construction marks in the same coordinates as the printed rule.
# Offsets below follow directly from T, V, H, G, R in the compiler's frame.
def register(motif):
    axis = "#356d71"
    turn = "#994f33"
    width = 400
    scale = 1.36
    left = 248
    elements = [f'<title>{motif.title} · Repeat register</title>',definition(motif),
                f'<rect width="840" height="1188" fill="{PAPER}"/>',
                f'<path d="M48 44H792 M48 145H792 M48 1044H792" stroke="{INK}" stroke-width="2"/>',
                label(48,34,"FIELD ORNAMENTS  /  PRINT ROOM",11,extra='letter-spacing="1.9"'),
                label(792,34,"CONSTRUCTION PLATE",11,extra='text-anchor="end" letter-spacing="1.9"'),
                label(45,108,"Reading the repeat",48,family="serif"),
                fitted_label(motif.title,"register-name",589,106,200,22,12,italic=True),
                label(48,133,"Four consecutive units. The tinted column is one complete horizontal period.",13)]
    for index,(key,group) in enumerate(GROUPS.items()):
        top = 159+index*126
        axes = []
        if key in ("p1m1","p2mg","p2mm"):
            for x in range(PHASE, width,50):
                axes.append(f'<path data-guide="cross" d="M{x} 0V68" stroke="{axis}" stroke-width=".85" stroke-dasharray="2 1.7"/>')
        if key in ("p11m","p2mm"):
            axes.append(f'<path data-guide="spine" d="M0 34H400" stroke="{axis}" stroke-width=".85" stroke-dasharray="2 1.7"/>')
        if key in ("p11g","p2mg"):
            x = 118
            axes.append(f'<path data-guide="glide" d="M{x} 34h50 m-5 -3l5 3 -5 3" stroke="{turn}" stroke-width="1.2" fill="none"/>')
        if key in ("p2","p2mm","p2mg"):
            first = (PHASE+(25 if key=="p2mg" else 0)) % 50
            for x in range(first, width,50):
                axes.append(f'<circle data-guide="turn" cx="{x}" cy="34" r="2.2" stroke="{turn}" fill="{PAPER}" stroke-width="1.05"/>')
        marks = ''.join(f'<path d="M{x} 0v5 M{x} 63v5" stroke="{INK}" stroke-width="1"/>' for x in range(0,401,100))
        elements += [label(48,top+42,group.label,21,family="serif"),
                     label(49,top+66,key,13,family="monospace",color=RUST),
                     f'<g transform="translate({left} {top}) scale({f(scale)})"><rect width="400" height="68" fill="#f9f6eb"/>',
                     '<rect x="100" width="100" height="68" fill="#dce1ce"/>',
                     f'<clipPath id="register-{key}"><rect width="400" height="68"/></clipPath>',
                     f'<g clip-path="url(#register-{key})">{impressions(group,width)}{"".join(axes)}</g>{marks}</g>']
    elements += [label(48,1081,"REGISTER KEY",11,extra='letter-spacing="1.6"'),
                 f'<path d="M49 1110h39" fill="none" stroke="{axis}" stroke-width="1.4" stroke-dasharray="4 3"/>',
                 label(97,1115,"Mirror axis",16,family="serif"),
                 f'<path d="M279 1110h40m-7 -4l7 4 -7 4" fill="none" stroke="{turn}" stroke-width="1.5"/>',
                 label(330,1115,"Half-period glide",16,family="serif"),
                 f'<circle cx="605" cy="1110" r="4" stroke="{turn}" fill="{PAPER}" stroke-width="1.5"/>',
                 label(620,1115,"Half-turn centre",16,family="serif"),
                 label(48,1158,"FOLIO RHYTHM  /  ORCHARD RULES",10,extra='letter-spacing="1.5"'),
                 label(792,1158,"Enlarged construction view",12,extra='text-anchor="end"')]
    return wrap(210,297,840,1188,"\n".join(elements))

def compile_edition(source,folder,pitch,length):
    if not (math.isfinite(pitch) and 10 <= pitch <= 60 and math.isfinite(length) and 5 <= length <= 600):
        raise ValueError("use pitch 10–60 mm and strip length 5–600 mm")
    motif = read_motif(source)
    if folder.exists():
        raise ValueError("choose a new output directory")
    folder.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        edition = Path(tmp)/"edition"
        for name in ("units","strips"):
            (edition/name).mkdir(parents=True)
        for key in GROUPS:
            for name,width in (("units",pitch),("strips",length)):
                (edition/name/f"{key}.svg").write_text(strip(motif,key,pitch,width),encoding="utf-8")
        (edition/"specimen.svg").write_text(catalogue(motif,pitch),encoding="utf-8")
        (edition/"register.svg").write_text(register(motif),encoding="utf-8")
        edition.rename(folder)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motif",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--pitch",type=float,default=22)
    parser.add_argument("--length",type=float,default=135)
    args = parser.parse_args()
    try:
        compile_edition(args.motif,args.output,args.pitch,args.length)
    except (OSError,ValueError,ET.ParseError) as err:
        parser.exit(2,f"frieze: {err}\n")
    print("7 repeat units, 7 physical-length rules, 1 A4 specimen and 1 register proof")

if __name__ == "__main__":
    main()

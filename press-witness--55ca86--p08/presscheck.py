"""Object-level evidence for a bounded PDF/X-4 handoff, with no file mutations."""
import hashlib
import math
import xml.etree.ElementTree as ET

import pikepdf as p
from paint_evidence import color_space

PROCESS = {"Cyan", "Magenta", "Yellow", "Black"}
SPECIAL = PROCESS | {"All", "None"}
PT = 25.4 / 72
RULES = {
    "pdfx.xmp": "Catalog XMP contains exactly PDF/X-4 in the PDF/X identification namespace",
    "intent.cmyk": "One GTS_PDFX output intent with a named output condition and embedded CMYK printer ICC header",
    "job.pages": "Physical page count equals the work order",
    "box.trim": "Explicit TrimBox exists on page (shop requires TrimBox, even for jobs using ArtBox)",
    "box.bleed": "Explicit BleedBox encloses TrimBox by requested mm on each edge",
    "box.bounds": "MediaBox contains CropBox, which contains effective BleedBox and TrimBox",
    "job.trim": "Rotated, UserUnit-scaled effective trim dimensions agree with the work order",
    "font.program": "Named font resources in inspected scopes have nonempty embedded programs",
    "content.coverage": "Identify reachable page/Form paint resources, image spaces, colored tiling patterns and axial/radial shading spaces; gaps listed",
    "ink.declared": "Named Separation/DeviceN resources and colorants of inspected images/shadings fall within the shop allowlist",
    "ink.rendered": "Selected page produced identifiable process plates; all rendered spot plates with nonwhite pixels are allowed",
}

def ref(obj, fallback="direct"):
    if obj is None:
        return fallback
    num, gen = getattr(obj, "objgen", (0,0))
    return f"{num} {gen} R" if num else fallback

def result(rule, ok, page, object_ref, **data):
    return dict(rule=rule, state={True:"pass",False:"fail",None:"unknown"}[ok],
                page=page, object=object_ref, evidence=data)

def ancestor(node, key):
    seen = set()
    while node is not None:
        if key in node:
            return node[key], node
        token = ref(node)
        if token in seen:
            raise ValueError("cycle in /Pages tree")
        seen.add(token)
        node = node.get("/Parent")
    return None, None

def resolve_boxes(page):
    boxes = {}
    for key, base in (("MediaBox",None),("CropBox","MediaBox"),("TrimBox","CropBox"),("BleedBox","CropBox")):
        lookup = "/"+key
        if key in {"MediaBox","CropBox"}:
            value, owner = ancestor(page, lookup)
        else:
            value, owner = page.get(lookup), page
        if value is None:
            if base is None:
                raise ValueError("missing mandatory MediaBox")
            boxes[key] = dict(rect=boxes[base]["rect"], origin="default:"+base, object=boxes[base]["object"])
            continue
        rect = [float(x) for x in value]
        if len(rect)!=4 or not all(map(math.isfinite,rect)) or rect[0]>=rect[2] or rect[1]>=rect[3]:
            raise ValueError("invalid "+key)
        boxes[key] = dict(rect=rect, origin="explicit" if ref(owner)==ref(page) else "inherited",object=ref(owner))
    return boxes

def geometry(page, number, job, checks):
    boxes = resolve_boxes(page)
    scale = float(page.get("/UserUnit",1))
    raw_rotation, rotation_source = ancestor(page, "/Rotate")
    rotation = float(raw_rotation or 0)
    if not math.isfinite(scale) or scale<=0 or rotation%90 != 0:
        raise ValueError("invalid UserUnit or Rotate")
    rot = int(rotation)%360
    media, crop, trim, bleed = (boxes[k]["rect"] for k in ("MediaBox","CropBox","TrimBox","BleedBox"))
    width, height = (trim[2]-trim[0])*scale*PT, (trim[3]-trim[1])*scale*PT
    dims = [height,width] if rot in {90,270} else [width,height]
    margins = [n*scale*PT for n in (trim[0]-bleed[0],trim[1]-bleed[1],bleed[2]-trim[2],bleed[3]-trim[3])]
    def encloses(a,b):
        return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
    def add(rule,ok,**data):
        checks.append(result(rule,ok,number,ref(page),**data))
    add("box.trim",boxes["TrimBox"]["origin"]=="explicit",**boxes["TrimBox"])
    add("box.bounds",encloses(media,crop) and encloses(crop,bleed) and encloses(crop,trim),boxes=boxes)
    add("box.bleed",boxes["BleedBox"]["origin"]=="explicit" and
        min(margins)+1e-7>=job["bleed_mm"],left_bottom_right_top_mm=margins,required_mm=job["bleed_mm"],**boxes["BleedBox"])
    add("job.trim",all(abs(a-b)<=job["tolerance_mm"] for a,b in zip(dims,job["trim_mm"])),
        actual_mm=dims,expected_mm=job["trim_mm"],rotation=rot,rotation_object=ref(rotation_source,"default:0"),user_unit=scale)

def metadata(doc, checks):
    root = doc.Root
    xmp = root.get("/Metadata")
    values = []
    key = "{http://www.npes.org/pdfx/ns/id/}GTS_PDFXVersion"
    try:
        if xmp is not None:
            tree = ET.fromstring(xmp.read_bytes())
            values = [n.attrib[key].strip() for n in tree.iter() if key in n.attrib]
            values.extend((n.text or "").strip() for n in tree.iter(key))
        checks.append(result("pdfx.xmp",bool(values) and set(values)=={"PDF/X-4"},None,ref(xmp,ref(root)),
                             xmp=values,info_dictionary=str(doc.trailer.get("/Info",{}).get("/GTS_PDFXVersion",""))))
    except (ValueError,AttributeError,p.PdfError,ET.ParseError) as exc:
        checks.append(result("pdfx.xmp",None,None,ref(xmp),reason=str(exc)))
    intents = []
    for intent in root.get("/OutputIntents",[]):
        if str(intent.get("/S"))!="/GTS_PDFX":
            continue
        profile = intent.get("/DestOutputProfile")
        data = profile.read_bytes() if isinstance(profile,p.Stream) else b""
        header_ok = (len(data)>=132 and int.from_bytes(data[:4],"big")==len(data)
                     and data[12:20]==b"prtrCMYK" and data[36:40]==b"acsp" and profile.get("/N")==4)
        condition = str(intent.get("/OutputConditionIdentifier",""))
        intents.append(dict(intent=ref(intent,ref(root)+"/OutputIntents"),profile=ref(profile),condition=condition,
                            header_ok=bool(header_ok),length=len(data),sha256=hashlib.sha256(data).hexdigest() if data else None))
    checks.append(result("intent.cmyk",len(intents)==1 and bool(intents[0]["condition"]) and intents[0]["header_ok"],
                         None,ref(root),intents=intents))

def font_check(font, name, owner, number, checks):
    origin = ref(font,owner+" "+name)
    for face in font.get("/DescendantFonts",[font]):
        desc = face.get("/FontDescriptor")
        programs = []
        if desc is not None:
            for key in ("/FontFile","/FontFile2","/FontFile3"):
                stream = desc.get(key)
                if isinstance(stream,p.Stream):
                    programs.append(dict(key=key,object=ref(stream),bytes=len(stream.read_bytes())))
        type3 = str(face.get("/Subtype"))=="/Type3"
        checks.append(result("font.program",None if type3 else any(x["bytes"] for x in programs),number,
                             ref(face,origin),resource=name,font=str(face.get("/BaseFont","")),
                             descriptor=ref(desc),programs=programs,reason="Type3 glyph procedures require inspection" if type3 else ""))

def names_for(space):
    if not isinstance(space,p.Array) or len(space)<2:
        return []
    if str(space[0])=="/Separation":
        return [str(space[1])[1:]]
    if str(space[0])=="/DeviceN":
        return [str(name)[1:] for name in space[1]]
    return []

def resources(page, number, job, checks):
    declared, selected, gaps, paint = {}, [], [], []
    num_fonts = 0
    allowed = set(job["allowed_spots"])
    def add_source(kind, owner, path, space, scope, **detail):
        description, inks, missing = color_space(space,scope)
        item=dict(kind=kind, object=ref(owner), context=path, color_space=description, **detail)
        paint.append(item)
        for ink in inks:
            if ink not in SPECIAL:
                declared.setdefault(ink,[]).append(dict(resource="/ColorSpace",object=ref(owner),context=path,kind=kind))
        gaps.extend(path+": "+why for why in missing)

    def shading_source(shade, owner, path, scope):
        if shade is None:
            gaps.append(path+": missing shading")
            return
        stype=shade.get("/ShadingType")
        if stype not in (2,3):
            gaps.append(path+": unsupported shading type "+str(stype))
        source=shade if ref(shade)!="direct" else owner
        add_source("shading",source,path,shade.get("/ColorSpace"),scope,shading_type=stype,
                   shading_object=ref(shade,"direct in "+ref(owner)),
                   coordinates=[float(v) for v in shade.get("/Coords",[])])

    def walk(node, scope, path, ancestry):
        nonlocal num_fonts
        obj = ref(node)
        if obj in ancestry or len(ancestry)>=64:
            gaps.append(path+": recursive or excessively deep form")
            return
        group=node.get("/Group",{})
        if group.get("/CS") is not None:
            add_source("transparency-group",node,path+"/Group",group.get("/CS"),scope)
        colors = scope.get("/ColorSpace",{})
        for key, space in colors.items():
            for ink in names_for(space):
                if ink not in SPECIAL:
                    declared.setdefault(ink,[]).append(dict(resource=str(key),object=ref(space,obj+" "+str(key)),context=path))
        for name,font in scope.get("/Font",{}).items():
            num_fonts += 1
            font_check(font,str(name),obj,number,checks)
        for inst in p.parse_content_stream(node):
            op = str(inst.operator)
            args = inst.operands
            if op in {"cs","CS"} and args:
                key = str(args[-1])
                for ink in names_for(colors.get(key)):
                    selected.append(dict(ink=ink,operator=op,resource=key,object=obj,context=path))
            if op in {"scn","SCN"} and args and isinstance(args[-1],p.Name):
                key=str(args[-1])
                pattern=scope.get("/Pattern",{}).get(key)
                place=path+key
                if pattern is None:
                    gaps.append(place+": unresolved pattern")
                elif pattern.get("/PatternType")==2:
                    if pattern.get("/ExtGState",{}).get("/SMask") is not None:
                        gaps.append(place+": shading pattern opacity mask")
                    shading_source(pattern.get("/Shading"),pattern,place+"/Shading",scope)
                elif pattern.get("/PatternType")==1 and pattern.get("/PaintType")==1:
                    paint.append(dict(kind="colored-tiling-pattern",object=ref(pattern),context=place))
                    walk(pattern,pattern.get("/Resources",{}),place,ancestry|{obj})
                else:
                    gaps.append(place+": uncolored or unsupported pattern")
            if op=="sh" and args:
                key=str(args[-1])
                shading_source(scope.get("/Shading",{}).get(key),node,path+key,scope)
            if op=="INLINE IMAGE":
                gaps.append(path+": inline image")
            if op=="Tf" and args and str(args[0]) not in scope.get("/Font",{}):
                gaps.append(path+": unresolved font "+str(args[0]))
            if op=="gs" and args:
                gs = scope.get("/ExtGState",{}).get(str(args[0]),{})
                if gs.get("/SMask") is not None and str(gs.get("/SMask"))!="/None":
                    gaps.append(path+": soft mask")
                if gs.get("/Font") is not None:
                    gaps.append(path+": ExtGState font")
            if op!="Do" or not args:
                continue
            name = str(args[0])
            child = scope.get("/XObject",{}).get(name)
            if child is None:
                gaps.append(path+": unresolved "+name)
            elif str(child.get("/Subtype"))=="/Form":
                walk(child,child.get("/Resources",scope),path+"/"+name[1:],ancestry|{obj})
            elif str(child.get("/Subtype"))=="/Image":
                place=path+name
                if child.get("/ImageMask",False):
                    gaps.append(place+": stencil uses current graphics color")
                    continue
                add_source("image",child,place,child.get("/ColorSpace"),scope,
                           width=child.get("/Width"),height=child.get("/Height"),
                           bits_per_component=child.get("/BitsPerComponent"))
                if any(key in child for key in ("/Mask","/SMask","/SMaskInData","/Alternates")):
                    gaps.append(place+": image mask or alternate image requires inspection")
            else:
                gaps.append(path+": unsupported XObject "+name)
    scope, owner = ancestor(page,"/Resources")
    walk(page,scope if scope is not None else {},"page",set())
    if page.get("/Annots"):
        gaps.append("annotation appearance streams")
    if not num_fonts:
        checks.append(result("font.program",None if gaps else True,number,ref(page),resources=0))
    checks.append(result("content.coverage",None if gaps else True,number,ref(page),
                         resource_owner=ref(owner),paint_sources=paint,uninspected=sorted(set(gaps))))
    unexpected = sorted(set(declared)-allowed)
    checks.append(result("ink.declared",not unexpected,number,ref(page),declared=declared,
                         selected=selected,unexpected=unexpected,allowed=sorted(allowed)))
    return declared

def inspect(pdf_path, job):
    checks, declarations = [], {}
    with p.open(pdf_path,inherit_page_attributes=False, attempt_recovery=False) as doc:
        if doc.is_encrypted:
            raise ValueError("encrypted PDF requires an unencrypted print handoff")
        count = len(doc.pages)
        try:
            metadata(doc,checks)
        except (ValueError,AttributeError,TypeError,p.PdfError) as exc:
            for rule in ("pdfx.xmp","intent.cmyk"):
                if not any(c["rule"]==rule for c in checks):
                    checks.append(result(rule,None,None,ref(doc.Root),reason=str(exc)))
        checks.append(result("job.pages",count==job["pages"],None,ref(doc.Root.Pages),actual=count,expected=job["pages"]))
        for i,pg in enumerate(doc.pages,1):
            node = pg.obj
            for function, rules in [(geometry,("box.trim","box.bleed","box.bounds","job.trim")),
                                    (resources,("font.program","content.coverage","ink.declared"))]:
                try:
                    values = function(node,i,job,checks)
                    if values is not None:
                        declarations[i]=sorted(values)
                except (ValueError,TypeError,AttributeError,p.PdfError,IndexError,KeyError,RuntimeError) as exc:
                    for rule in rules:
                        checks.append(result(rule,None,i,ref(node),reason=str(exc)))
        warnings = doc.get_warnings()
        return checks, declarations, count, str(doc.pdf_version), warnings

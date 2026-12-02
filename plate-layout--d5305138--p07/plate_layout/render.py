"""A vector-first, printable atlas. Coordinates are shared by SVG and PDF."""
from __future__ import annotations
from html import escape
from io import BytesIO
from pathlib import Path
import re
from . import __version__
from .io import records

W, H = 1190, 842
INK, MUTED, RULE, TEAL = "#192e37", "#526773", "#d8e1e4", "#166e66"
PALETTE = ["#c9e4d8", "#f3d9a3", "#d4dff2", "#eec7bc", "#dcd0e8", "#cde4ea", "#e7dfbf", "#cbd4d6", "#dce8bf", "#f2d1e2", "#c5dcba", "#e2d1be"]


def text_width(value, size):
    return sum(size if ord(c) > 255 else .57 * size for c in str(value))


def short(value, width, size):
    original = str(value)
    if text_width(original, size) <= width:
        return original
    value = original
    while value and text_width(value + "…", size) > width:
        value = value[:-1]
    return value + "…"


def wrap(value, width, size):
    """Conservative width wrapping, including CJK and long unbroken identifiers."""
    lines = []
    for paragraph in str(value).split("\n"):
        line = ""
        for token in re.findall(r"\s+|\S+", paragraph):
            if token.isspace():
                if line and not line.endswith(" "):
                    line += " "
                continue
            if line and text_width(line + token, size) > width:
                lines.append(line.rstrip())
                line = ""
            for char in token:
                if line and text_width(line + char, size) > width:
                    lines.append(line.rstrip())
                    line = ""
                line += char
        lines.append(line.rstrip())
    return lines or [""]


class Drawing:
    def __init__(self):
        self.items = []

    def rect(self, x, y, w, h, fill="none", stroke="none", radius=0, sw=1):
        self.items.append(("rect", x, y, w, h, fill, stroke, radius, sw))

    def line(self, x1, y1, x2, y2, color=RULE, sw=1):
        self.items.append(("line", x1, y1, x2, y2, color, sw))

    def text(self, x, y, value, size=12, color=INK, bold=False, anchor="start"):
        self.items.append(("text", x, y, str(value), size, color, bold, anchor))

    def polygon(self, points, fill):
        self.items.append(("polygon", points, fill))

    def paragraph(self, x, y, value, width, size=12, color=INK, leading=1.45):
        for i, line in enumerate(wrap(value, width, size)):
            self.text(x, y + i * size * leading, line, size, color)
        return y + len(wrap(value, width, size)) * size * leading

    def svg(self, title):
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title description">',
                 f'<title id="title">{escape(title)}</title>',
                 '<desc id="description">Frozen plate allocation and audit. A1 is the top-left well. The manifest preserves complete sample identities.</desc>',
                 '<g font-family="Arial, Noto Sans CJK SC, sans-serif">']
        for item in self.items:
            kind, *a = item
            if kind == "rect":
                x,y,w,h,fill,stroke,radius,sw = a
                parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius:g}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>')
            elif kind == "line":
                x1,y1,x2,y2,color,sw = a
                parts.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" stroke-width="{sw:g}"/>')
            elif kind == "text":
                x,y,value,size,color,bold,anchor = a
                parts.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(value)}</text>')
            else:
                points,fill = a
                parts.append('<polygon points="'+" ".join(f"{x:g},{y:g}" for x,y in points)+f'" fill="{fill}"/>')
        return "\n".join(parts + ["</g></svg>"]) + "\n"


def base(plan, section, subtitle, page=None):
    d = Drawing()
    d.rect(0, 0, W, H, "#ffffff")
    d.rect(46, 38, 7, 35, TEAL)
    d.text(67, 49, "PLATE LEDGER  /  EXPERIMENT DESIGN", 11, TEAL, True)
    d.text(67, 76, short(plan["spec"]["name"], 800, 27), 27, INK, True)
    d.text(1144, 48, section, 11, TEAL, True, "end")
    d.text(1144, 75, short(plan["spec"]["plate"]["plate_id"], 200, 16), 16, INK, True, "end")
    d.text(48, 109, subtitle, 12, MUTED)
    d.line(48, 126, 1142, 126)
    d.line(48, 781, 1142, 781)
    d.text(48, 802, f"PLAN {plan['plan_sha256'][:16]}   /   SEED {plan['result']['seed']}   /   v{plan['software']['version']}", 10, MUTED)
    d.text(1142, 802, "DESIGN RECORD  •  A1 AT TOP LEFT" + (f"  /  {page}" if page else ""), 10, MUTED, False, "end")
    d.text(48, 821, "Technical wells are not independent biological replicates. Descriptive allocation checks do not establish absence of biological bias.", 9, MUTED)
    return d


def map_page(plan, bounds=None):
    spec, result = plan["spec"], plan["result"]
    nr, nc = spec["plate"]["rows"], spec["plate"]["columns"]
    all_records = records(plan)
    treatment_names = sorted({s["treatment"] for s in spec["samples"]})
    codes = {t: f"T{i+1:02d}" for i,t in enumerate(treatment_names)}
    colors = {t: PALETTE[i % len(PALETTE)] for i,t in enumerate(treatment_names)}
    fixed = {f["well"] for f in spec["fixed_samples"]}
    r0,r1,c0,c1 = bounds or (0,nr,0,nc)
    rr,cc = r1-r0,c1-c0
    subtitle = f"{nr} × {nc} plate  /  {len(plan['units'])} sample wells  /  {result['metrics']['biological_units']} biological units  /  frozen allocation"
    if bounds:
        subtitle += f"  /  detail: rows {all_records[r0*nc]['row']}–{all_records[(r1-1)*nc]['row']}, columns {c0+1}–{c1}"
    d = base(plan, "PLATE DETAIL" if bounds else "PLATE MAP", subtitle)
    cell = min(830/cc, 516/rr, 74)
    x0 = 66 + (830 - cell*cc)/2
    y0 = 166 + (516 - cell*rr)/2
    d.rect(x0-11,y0-11,cell*cc+22,cell*rr+22,"#f6f8f9",RULE,12)
    for c in range(c0,c1):
        d.text(x0+(c-c0+.5)*cell,y0-23,c+1,12,INK,True,"middle")
    for r in range(r0,r1):
        d.text(x0-25,y0+(r-r0+.55)*cell,all_records[r*nc]["row"],12,INK,True,"middle")
        for c in range(c0,c1):
            rec=all_records[r*nc+c]; x=x0+(c-c0)*cell; y=y0+(r-r0)*cell
            status=rec["status"]; gap=max(2,cell*.055)
            fill=colors[rec["treatment"]] if status=="sample" else {"control":"#314b55","reserved":"#d4dde0","excluded_edge":"#f0f3f4","unused":"#ffffff"}[status]
            d.rect(x+gap,y+gap,cell-2*gap,cell-2*gap,fill,"#c9d5da",min(8,cell*.12),.8)
            if status=="sample":
                d.text(x+cell/2,y+cell*.46,codes[rec["treatment"]],min(16,cell*.32),INK,True,"middle")
                d.text(x+cell/2,y+cell*.74,rec["unit_id"],min(12,cell*.25),MUTED,False,"middle")
                if rec["well"] in fixed:
                    d.polygon([(x+gap,y+gap),(x+gap+cell*.18,y+gap),(x+gap,y+gap+cell*.18)],TEAL)
            elif status=="control":
                code={"blank":"BLK","positive":"POS","negative":"NEG","reference":"REF"}[rec["control_kind"]]
                d.text(x+cell/2,y+cell*.46,code,min(15,cell*.3),"#ffffff",True,"middle")
                d.text(x+cell/2,y+cell*.74,rec["well"],min(11,cell*.23),"#e0ecee",False,"middle")
            elif status=="excluded_edge":
                a=cell*.36; b=cell*.64
                d.line(x+a,y+a,x+b,y+b,"#b4c3ca",1)
                d.line(x+a,y+b,x+b,y+a,"#b4c3ca",1)
            else:
                d.text(x+cell/2,y+cell*.58,"R" if status=="reserved" else "·",min(16,cell*.32),MUTED,False,"middle")
    sx=938
    d.text(sx,169,"TREATMENT KEY",11,TEAL,True)
    for i,t in enumerate(treatment_names[:8]):
        y=194+i*34
        d.rect(sx,y-14,43,25,colors[t],RULE,4)
        d.text(sx+21.5,y+3,codes[t],10,INK,True,"middle")
        d.text(sx+54,y,short(t,137,11),11,INK,True)
        count=sum(1 for u in plan["units"] if u["treatment"]==t)
        d.text(sx+54,y+16,f"{count} technical wells",10,MUTED)
    key_end=194+min(8,len(treatment_names))*34
    if len(treatment_names)>8:
        d.text(sx,key_end-3,f"+{len(treatment_names)-8} groups: see manifest",10,MUTED)
        key_end+=16
    legend_y=max(402,key_end+9)
    d.line(sx,legend_y,1142,legend_y)
    d.text(sx,legend_y+25,"READING THE MAP",11,TEAL,True)
    d.paragraph(sx,legend_y+48,"U0001 = sample unit\nBLK / POS / NEG / REF = control\nR = reserved; × = excluded edge\n· = unused eligible well\nCorner marker = fixed sample\nFull identities: manifest pages",202,10.5,MUTED,1.65)
    m=result["metrics"]
    d.line(48,701,1142,701)
    d.text(66,724,"PLATE-WIDE ALLOCATION LOSS",10,TEAL,True)
    d.text(427,724,"PLATE-WIDE SAME-GROUP PAIRS",10,TEAL,True)
    d.text(704,724,"HARD CONSTRAINTS",10,TEAL,True)
    d.text(66,750,f"ROW {m['row_loss']:.3f}   /   COLUMN {m['column_loss']:.3f}",17,INK,True)
    d.text(427,750,f"{m['adjacent_treatment_pairs']} treatment   /   {m['adjacent_biological_pairs']} biological",16,INK,True)
    d.text(704,750,"SATISFIED",17,TEAL,True)
    return d


def audit_page(plan):
    result,spec=plan["result"],plan["spec"]; m=result["metrics"]
    d=base(plan,"RANDOMIZATION AUDIT","Objective, observed row/column association, candidate provenance and declared constraints")
    d.text(48,164,"01  /  CAPACITY-AWARE BALANCE",13,TEAL,True)
    d.paragraph(48,189,"Each treatment targets its share of eligible capacity in every row and column. Excluded, reserved and control wells do not contribute capacity. Squared deviations are divided by the number of technical sample wells.",515,13)
    d.text(48,270,f"ROW LOSS  {m['row_loss']:.5f}     COLUMN LOSS  {m['column_loss']:.5f}",14,INK,True)
    d.text(48,307,"02  /  OBSERVED ASSOCIATION",13,TEAL,True)
    d.paragraph(48,332,"Cramér's V uses occupied sample margins, separately for treatment × row and treatment × column. It is descriptive; technical repeats are not independent observations. Degenerate tables report undefined. No hypothesis-test p-values are reported.",515,13)
    fmt=lambda v: "undefined" if v is None else f"{v:.5f}"
    d.text(48,424,f"ROW V  {fmt(m['row_association']['cramers_v'])}     COLUMN V  {fmt(m['column_association']['cramers_v'])}",14,INK,True)
    d.text(48,463,"03  /  REPLAY AND SELECTION",13,TEAL,True)
    policy=result.get("selection_policy","minimum_objective")
    d.paragraph(48,488,f"Method: {result['method']}. Candidates: {len(result['candidates'])}; selected: {result['selected_candidate']}. Policy: {policy}. Soft-swap budget: {result['settings']['iterations']} per candidate. Reproducible optimization does not uniformly sample feasible layouts. START H counts initial hard violations; an invalid start is not a valid baseline.",515,11.5)
    weights=spec["weights"]
    d.paragraph(48,620,f"Objective weights  /  row {weights['row']:g}; column {weights['column']:g}; adjacent treatment {weights['adjacent_treatment']:g}; adjacent biological {weights['adjacent_biological']:g}. Adjacency means an orthogonal pair of occupied sample wells.",515,11,MUTED)
    d.line(593,151,593,674)
    d.text(626,164,"CANDIDATE LEDGER",13,TEAL,True)
    for x,text in [(626,"ID"),(665,"SEED END"),(792,"START"),(878,"START H"),(968,"BEST"),(1062,"VALID")]:
        d.text(x,195,text,10,MUTED,True)
    d.line(626,207,1142,207)
    for i,c in enumerate(result["candidates"][:6]):
        y=230+34*i
        if c["candidate"]==result["selected_candidate"]: d.rect(619,y-19,523,30,"#eaf4ef",radius=3)
        d.text(626,y,c["candidate"],12,INK,True)
        d.text(665,y,str(c["seed"])[-9:],11,MUTED)
        initial=c.get("initial_objective")
        d.text(792,y,"—" if initial is None else f"{initial:.3f}",11)
        d.text(878,y,c.get("initial_hard_violations") if c.get("initial_hard_violations") is not None else "—",11)
        d.text(968,y,f"{c['metrics']['objective']:.3f}" if c["feasible"] else "—",11)
        d.text(1062,y,"YES" if c["feasible"] else "NO",11,TEAL if c["feasible"] else "#a54431",True)
    y=230+34*min(6,len(result["candidates"]))
    if len(result["candidates"])>6:
        d.text(626,y,f"{len(result['candidates'])-6} further candidates in candidates.csv",10,MUTED)
    sy=max(450,y+25)
    d.line(626,sy-20,1142,sy-20)
    d.text(626,sy,"DECLARED RULES",13,TEAL,True)
    control_wells=sum(len(c["wells"]) for c in spec["controls"])
    rules=f"Edge exclusion: {spec['edge_exclusion']} ring(s)\nReserved: {len(spec['reserved'])}; control wells: {control_wells}\nFixed sample units: {len(spec['fixed_samples'])}"
    active=[f"{k}: {v}" for k,v in spec["constraints"].items() if v not in (None,False)]
    rules+="\n"+("\n".join(active) if active else "No additional adjacency or group-count hard rules.")
    d.paragraph(626,sy+25,rules,516,11,MUTED,1.5)
    d.rect(48,697,1094,64,"#f1f5f5",radius=6)
    d.paragraph(65,720,"INTERPRETATION  /  Balance controls allocation geometry, not unmeasured biology. A low score cannot guarantee a successful assay. Preserve the frozen plan, sample manifest and exported CSV together; independently validate again after transfer.",1058,12,INK,1.5)
    return d


def feasibility_page(plan):
    result=plan["result"]; settings=result["settings"]
    d=base(plan,"FEASIBILITY SEARCH","Constructive initialization  /  bounded search accounting  /  independently checked initial witnesses")
    d.text(48,165,"CONSTRUCT, THEN OPTIMIZE",14,TEAL,True)
    d.paragraph(48,192,"A fully occupied graph with two effective groups is colored by connected components. General cases use a counted constraint search over treatments or biological groups, including empty wells. Fixed units and row/column caps remain hard constraints.",510,13)
    d.text(628,165,"WHAT THE STATUS MEANS",14,TEAL,True)
    d.paragraph(628,192,"FEASIBLE means a concrete initial witness was found and independently checked. UNKNOWN means a search budget ended; ordinary swaps may still find a feasible final candidate. Only completed proofs are called infeasible, and those inputs are not exported as usable layouts.",514,13)
    d.text(48,306,f"MODE {settings['initializer']}   /   PER-CANDIDATE LIMITS: {settings['feasibility_nodes']:,} decision alternatives + {settings['feasibility_work']:,} work units",12,INK,True)
    for x,label in [(48,"ID"),(93,"INITIALIZER"),(285,"INITIAL STATUS"),(428,"DECISIONS"),(589,"WORK"),(786,"START H"),(919,"START SCORE"),(1065,"FINAL VALID")]:
        d.text(x,348,label,10,MUTED,True)
    d.line(48,363,1142,363)
    names={"bipartite_components":"2-color components","counted_csp":"Counted CSP","unconstrained_shuffle":"Unconstrained shuffle","random":"Random baseline"}
    for i,c in enumerate(result["candidates"][:6]):
        init=c["initialization"]; y=391+i*39
        if c["candidate"]==result["selected_candidate"]: d.rect(41,y-22,1101,33,"#eaf4ef",radius=4)
        d.text(48,y,c["candidate"],12,INK,True); d.text(93,y,names[init["method"]],11)
        status=init["status"].upper().replace("_"," ")
        d.text(285,y,status,10,TEAL if status=="FEASIBLE" else MUTED,True)
        d.text(428,y,f"{init['nodes']:,}",12); d.text(589,y,f"{init['work']:,}",12)
        d.text(786,y,c["initial_hard_violations"],12); d.text(919,y,f"{c['initial_objective']:.5f}",12)
        d.text(1065,y,"YES" if c["feasible"] else "NO",11,TEAL if c["feasible"] else "#a54431",True)
    if len(result["candidates"])>6: d.text(48,638,f"{len(result['candidates'])-6} further candidates are recorded in plan.json and candidates.csv.",11,MUTED)
    models=sorted({c["initialization"].get("work_model","domain-scan-v1") for c in result["candidates"]})
    d.text(48,649,"WORK MODEL  /  "+", ".join(models),10,MUTED,True)
    d.paragraph(48,672,"Decision and work budgets are additional to soft swaps. Work counts inspections and approximate 64-bit support/DP words, not milliseconds; totals from different work models are not comparable. Full initial witnesses and counter breakdowns are frozen in plan.json.",1094,11,MUTED)
    d.rect(48,720,1094,40,"#f1f5f5",radius=6)
    d.text(65,745,"AUDIT LIMIT  /  The independent verifier recalculates witness validity and scores; it does not re-execute the search trace or certify randomness.",11,INK)
    return d


def manifest_pages(plan):
    recs=[r for r in records(plan) if r["status"] in {"sample","control"}]
    columns=[(48,65,"WELL"),(123,70,"UNIT"),(203,270,"SAMPLE / LABEL"),(486,220,"TREATMENT / CONTROL"),(719,280,"BIOLOGICAL REPLICATE"),(1012,110,"TECHNICAL")]
    rows=[]
    for r in recs:
        identity=r["sample_id"] if r["status"]=="sample" else r["control_id"]
        if r["label"] and r["label"]!=identity: identity+="\n"+r["label"]
        values=[r["well"],r["unit_id"] or "CTRL",identity,r["treatment"] or r["control_kind"].upper(),r["biological_replicate"] or "—",r["technical_replicate"] or "—"]
        wrapped=[wrap(v,width,11) for v,(_,width,_) in zip(values,columns)]
        rows.append((max(map(len,wrapped))*15+14,wrapped))
    if not rows:
        rows=[(44,[["—"],["—"],["No sample or control wells"],["—"],["—"],["—"]])]
    grouped=[]; current=[]; used=0
    for height,values in rows:
        if current and used+height>557:
            grouped.append(current); current=[]; used=0
        current.append((height,values)); used+=height
    if current: grouped.append(current)
    pages=[]
    for i,page_rows in enumerate(grouped,1):
        d=base(plan,"WELL MANIFEST",f"Complete sample identities  /  physical row-major order  /  manifest {i} of {len(grouped)}",f"M{i:02d}")
        for x,width,title in columns: d.text(x,158,title,10,TEAL,True)
        d.line(48,171,1142,171)
        y=192
        for height,values in page_rows:
            for (x,_,_),lines in zip(columns,values):
                for j,line in enumerate(lines): d.text(x,y+j*15,line,11,INK)
            d.line(48,y+height-20,1142,y+height-20)
            y+=height
        pages.append((f"manifest-{i:02d}",d))
    return pages


def atlas_pages(plan):
    nr,nc=plan["spec"]["plate"]["rows"],plan["spec"]["plate"]["columns"]
    pages=[("plate",map_page(plan))]
    if nr>8 or nc>12:
        n=0
        for r in range(0,nr,8):
            for c in range(0,nc,12):
                n+=1; pages.append((f"plate-detail-{n:02d}",map_page(plan,(r,min(nr,r+8),c,min(nc,c+12)))))
    pages.append(("audit",audit_page(plan)))
    if plan["result"].get("initialization_schema_version")==1: pages.append(("feasibility",feasibility_page(plan)))
    return pages+manifest_pages(plan)


def pdf_bytes(pages):
    try:
        import reportlab
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.lib.colors import HexColor
    except ImportError as exc:
        raise RuntimeError("PDF export needs ReportLab. Install requirements.txt, or request --formats csv,svg.") from exc
    font_dir=Path(reportlab.__file__).parent/"fonts"
    for name,file in [("LedgerSans","Vera.ttf"),("LedgerBold","VeraBd.ttf")]:
        if name not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(TTFont(name,str(font_dir/file)))
    if "STSong-Light" not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    buffer=BytesIO(); pw,ph=841.8898,595.2756
    canvas=Canvas(buffer,pagesize=(pw,ph),invariant=1,pageCompression=1)
    canvas.setTitle("Plate Ledger | frozen layout and audit"); canvas.setAuthor("Plate Ledger")
    for _,drawing in pages:
        canvas.saveState(); canvas.scale(pw/W,ph/H)
        for item in drawing.items:
            kind,*a=item
            if kind=="rect":
                x,y,w,h,fill,stroke,radius,sw=a
                if fill!="none": canvas.setFillColor(HexColor(fill))
                if stroke!="none": canvas.setStrokeColor(HexColor(stroke))
                canvas.setLineWidth(sw)
                canvas.roundRect(x,H-y-h,w,h,radius,stroke=int(stroke!="none"),fill=int(fill!="none"))
            elif kind=="line":
                x1,y1,x2,y2,color,sw=a; canvas.setStrokeColor(HexColor(color)); canvas.setLineWidth(sw); canvas.line(x1,H-y1,x2,H-y2)
            elif kind=="text":
                x,y,value,size,color,bold,anchor=a
                font="STSong-Light" if any(ord(c)>=0x2e80 for c in value) else ("LedgerBold" if bold else "LedgerSans")
                canvas.setFont(font,size); canvas.setFillColor(HexColor(color))
                draw={"start":canvas.drawString,"middle":canvas.drawCentredString,"end":canvas.drawRightString}[anchor]
                draw(x,H-y,value)
            else:
                points,fill=a; path=canvas.beginPath(); path.moveTo(points[0][0],H-points[0][1])
                for x,y in points[1:]: path.lineTo(x,H-y)
                path.close(); canvas.setFillColor(HexColor(fill)); canvas.drawPath(path,stroke=0,fill=1)
        canvas.restoreState(); canvas.showPage()
    canvas.save()
    return buffer.getvalue()

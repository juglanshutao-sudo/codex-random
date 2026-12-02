"""Self-contained field packet; no network, JavaScript, fonts or external assets."""
from fractions import Fraction
from html import escape

def e(text):
    return escape(str(text), quote=True)

def fmt(num, precision=2):
    return f"{float(Fraction(num)):.{precision}f}".rstrip("0").rstrip(".") if precision else str(round(Fraction(num)))

def table(heads, rows):
    head = "".join(f"<th>{e(t)}</th>" for t in heads)
    body = "".join("<tr>"+ "".join(f"<td>{e(t)}</td>" for t in row)+"</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

def roll_map(roll):
    length = Fraction(roll["length_yd"])
    width = max(Fraction(s["width_in"]) for s in roll["segments"])
    x = lambda v: 54 + float(Fraction(v)/length)*730
    y = lambda v: 118 - float(Fraction(v)/width)*84
    parts = ['<svg viewBox="0 0 818 150" role="img" aria-label="Roll map, length in yards and distance from left selvedge in inches">']
    for seg in roll["segments"]:
        a,b,top = x(seg["start_yd"]),x(seg["end_yd"]),y(seg["width_in"])
        parts.append(f'<rect x="{a}" y="{top}" width="{b-a}" height="{118-top}" fill="#e6eee7" stroke="#687f72"/>')
    for i in range(6):
        pos = length*i/5
        parts.append(f'<path d="M{x(pos)},30v89" stroke="#81948a" stroke-dasharray="2 4"/><text x="{x(pos)}" y="140" text-anchor="middle">{fmt(pos)}</text>')
    parts.append(f'<text x="44" y="39" text-anchor="end">{fmt(width)}″</text><text x="44" y="118" text-anchor="end">0″</text>')
    # Group markers within a physical label cell. Cell centers are separated even
    # when two points straddle a cell boundary; leaders preserve their positions.
    groups = {}
    for d in roll["defects"]:
        a,b,h = x(d["at_yd"]),x(d["to_yd"]),y(d["across_in"])
        col = min(17, max(0, int((a - 54) * 18 / 730)))
        band = min(2, max(0, int((h - 34) * 3 / 84)))
        groups.setdefault((col,band), []).append((d,a,h))
        if d["kind"] == "run":
            parts.append(f'<path d="M{a},{h}H{b}" stroke="#923b2d" stroke-width="4"/>')
    badges, legend = [], []
    for index, ((col,band), members) in enumerate(groups.items(), 1):
        name = f"G{index}"
        cx = 54 + (col + .5) * 730 / 18
        cy = 34 + (band + .5) * 84 / 3
        ids = ", ".join(d["id"] for d,_,_ in members)
        legend.append(f'<span>{name} → {e(ids)}</span>')
        for x0,y0 in sorted({(a,h) for _,a,h in members}):
            parts.append(f'<path d="M{cx},{cy}L{x0},{y0}" stroke="#6e352b" stroke-width="1.4"/>')
            parts.append(f'<circle cx="{x0}" cy="{y0}" r="3" fill="#923b2d"/>')
        badges.append(f'<g class="map-badge"><title>{name} → {e(ids)}</title><rect x="{cx-13}" y="{cy-8}" width="26" height="16" rx="3" fill="#fff" stroke="#6e352b"/><text x="{cx}" y="{cy+4}" text-anchor="middle">{name}</text></g>')
    parts += badges
    parts.append('</svg>')
    if legend:
        parts.append('<div class="legend" aria-label="Map key">'+"".join(legend)+'</div>')
    return "".join(parts)


def css_text(raw):
    # A CSS quoted string in an HTML style element must also escape '<'.
    return '"'+''.join(ch if ch.isalnum() or ch in " /._-" else chr(92)+format(ord(ch),"x")+" " for ch in str(raw))+'"'


def page_style(name, identity):
    return ("@page "+name+"{@top-left{content:"+css_text(identity)+
            ";font:8pt sans-serif;color:#345445}@bottom-right{content:'Page ' counter(page);font:8pt sans-serif}}")


def comparison_report(data):
    diff = data["comparison"]
    first, second = data["contract"], diff["contract"]
    parts = [f'<section style="page:comparison"><p class="over">{e(data["lot"])}</p><h2>Contract comparison</h2>',
             '<p>Scenario only. The signed receiving decision uses the selected contract. Both columns use the same measured widths and flags.</p>',
             table(("Setting","Selected","Candidate"), [(key.replace("_"," "), first[key],second[key])
                   for key in first if first[key] != second[key]] or [("Settings","Identical","Identical")]),
             table(("Scope","Selected pts → candidate","Score / 100 yd²","Selected → candidate disposition"),[
                (name, f'{a["points"]} → {b["points"]}', f'{fmt(a["score_exact"],4)} → {fmt(b["score_exact"],4)}',
                 f'{a["decision"]} → {b["decision"]}') for name,a,b in
                [("Lot",diff["selected"],diff["candidate"])]+[(r["id"],r["selected"],r["candidate"]) for r in diff["rolls"]]]),
             f'<p>Candidate lot rationale · {e(diff["candidate_reason"])}</p><h3>Changed running yards</h3>']
    rows = []
    for r in diff["rolls"]:
        for v in r["yards"]:
            a,b = v["selected"], v["candidate"]
            def entries(view):
                return ", ".join(f"{key} × {p}" for key,p in view["entries"]) or "—"
            rows.append((r["id"],v["yard"],entries(a),entries(b),f'{a["raw"]} → {b["raw"]}',f'{a["points"]} → {b["points"]}'))
    parts.append(table(("Roll","Yard #","Selected flags","Candidate flags","Raw","After cap"),rows)
                 if rows else "<p>All running-yard deductions match.</p>")
    return "".join(parts)+"</section>"


def build_report(data):
    c = data["contract"]
    content = [f'<header><p>ROLL INSPECT &nbsp; / &nbsp; RECEIVING QUALITY</p><h1>{e(data["lot"])}</h1><p>Inspector &nbsp; {e(data["inspector"])} &nbsp; · &nbsp; Contract &nbsp; {e(c["id"])}</p></header>',
               f'<h2>Lot disposition &nbsp; <b>{data["decision"]}</b></h2><p>{e(data["reason"])}</p>',
               f'<p class="calculation">{data["points"]} points ÷ {fmt(data["area_yd2"])} yd² × 100 = <strong>{fmt(data["score_exact"],4)}</strong> points / 100 yd²</p>',
               table(("Roll","Measured yd²","Points","Points / 100 yd²","Result"),
                     [(r["id"],fmt(r["area_yd2"]),r["points"],fmt(r["score_exact"],4),r["decision"]) for r in data["rolls"]]),
               '<h2>Contract in use</h2>',table(("Condition","Selected rule"),[
                 ("Mark · longest dimension","≤3 in → 1; ≤6 → 2; ≤9 → 3; above 9 → 4"),
                 ("Hole", "Every hole → 4" if c["hole_rule"]=="always_four" else "≤25 mm → 2; above 25 mm → 4"),
                 ("Continuous defect", "4 for each touched linear yard" if c["continuous_rule"]=="four_per_touched_yard" else "4 once at start"),
                 ("Running yard", "Maximum 4 points per [start, end) linear yard; final partial yard has the same cap"),
                 ("Roll / lot limits",f'{c["roll_limit_per_100yd2"]} / {c["lot_limit_per_100yd2"]} points per 100 yd²; equality passes'),
                 ("Lot disposition","Lot over limit → reject. Otherwise a failed roll → recheck. Otherwise accept.")]),
               '<p class="sign">Receiving review __________________ &nbsp; Date __________ &nbsp; Release reference __________________</p>']
    page_rules = page_style("batch", data["lot"]+" / LOT DISPOSITION")
    for index, r in enumerate(data["rolls"]):
        page_name = f"roll{index}"
        identity = data["lot"]+" / "+r["id"]
        page_rules += page_style(page_name, identity)
        lu,wu,su = r["units"]
        content += [f'<section style="page:{page_name}"><p class="over">ROLL RECORD &nbsp; / &nbsp; {e(data["lot"])}</p><h2>{e(r["id"])} &nbsp; <b>{r["decision"]}</b></h2>',
                    f'<p>{fmt(r["length_yd"])} yd inspected · {fmt(r["area_yd2"])} yd² · {r["points"]} points · score <strong>{fmt(r["score_exact"],4)}</strong> against {e(c["roll_limit_per_100yd2"])} / 100 yd²</p>',
                    '<h3>Roll map</h3>',roll_map(r),
                    '<p class="small">Travel from roll head in yards → &nbsp; · &nbsp; 0″ = left selvedge &nbsp; · &nbsp; G = map group; follow the key to flag IDs &nbsp; · &nbsp; Line = continuous defect</p>',
                    table(("From yd","To yd (exclusive)","Usable width in"),
                          [(fmt(s["start_yd"],4),fmt(s["end_yd"],4),fmt(s["width_in"],4)) for s in r["segments"]]),
                    '<h3>Observations</h3>']
        if r["defects"]:
            content.append(table(("# / ID","Kind",f"At → to ({lu})",f"Across ({wu})",f"Size ({su})","Scoring rule","Raw","Observation"),[
                (f'{i} / {d["id"]}',d["kind"],d["at"]+((" → "+d["to"]) if d["to"] else ""),d["across"],d["size"] or "—",d["rule"].replace("_"," "),d["raw"],d["note"]) for i,d in enumerate(r["defects"],1)]))
        else:
            content.append("<p>No recorded defects.</p>")
        content += ['<h3>Running-yard deductions</h3>']
        if r["yards"]:
            content.append(table(("Yard #","From → to yd","Observations × raw points","Raw","Deduct","After cap"),
                [(v["yard"],f'{v["yard"]-1} → {fmt(min(Fraction(r["length_yd"]),v["yard"]),4)}',", ".join(f"{key} × {p}" for key,p in v["entries"]),
                v["raw"],v["raw"]-v["points"],v["points"]) for v in r["yards"]]))
        content += ['<p class="small">Unlisted yards carry zero points. Review defect IDs against the physical flags.</p>',
                    f'<div class="sign"><strong>{e(identity)}</strong> · {e(c["id"])}<br>Rechecked by __________________ &nbsp; Recheck date ____________<br>Finding / action __________________________________________</div></section>']
    if "comparison" in data:
        page_rules += page_style("comparison", data["lot"]+" / CONTRACT COMPARISON")
        content.append(comparison_report(data))
    css = """
    @page{size:A4 portrait;margin:14mm}*{box-sizing:border-box}body{max-width:960px;margin:2rem auto;padding:0 24px;font:15px/1.45 system-ui,sans-serif;color:#172e25;background:#fff}
    header{padding:18px 0;border-block:3px double #466353}header p,.over{letter-spacing:.09em;font-size:.8em}h1{font:2.5rem Georgia,serif;margin:12px 0}h2{font:1.7rem Georgia,serif;margin-bottom:0}h3{font:1.2rem Georgia,serif;margin-bottom:6px}
    b{font:700 .65em system-ui;border:1px solid;padding:3px 7px;vertical-align:middle}table{border-collapse:collapse;width:100%;font-size:.86em;margin:12px 0}th,td{text-align:left;padding:6px 7px;border-bottom:1px solid #b4c0b8;overflow-wrap:anywhere}th{color:#284f38;background:#eaf0eb}thead{display:table-header-group}tr{break-inside:avoid}section{border-top:2px solid;margin-top:2.5rem;break-before:page}svg{display:block;width:100%;height:auto}svg text{font:12px system-ui;fill:#203d2e}.calculation{font-size:1.12em}.small,.sign{font-size:.8em}.sign{margin-top:24px}.over{margin-top:16px}@media print{body{margin:0;padding:0;font-size:10pt}section{margin:0}h2,h3{break-after:avoid}svg{break-inside:avoid}th,td{padding:3px 4px}}
    """
    css += ".legend{display:flex;flex-wrap:wrap;gap:3px 16px;font-size:.78em}.legend span{break-inside:avoid}.sign{break-inside:avoid}main{page:batch}"+page_rules
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+e(data["lot"])+' · Roll Inspect</title><style>'+css+'</style><main>'+"".join(content)+'</main></html>'

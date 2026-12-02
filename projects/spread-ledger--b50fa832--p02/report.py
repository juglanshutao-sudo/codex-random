"""Portable, offline reading copy of the machine-readable ledger."""
from collections import Counter
from html import escape as e

CSS = """
:root{color-scheme:light;font-family:system-ui,sans-serif;color:#172e3b;background:#f5f2e9}
*{box-sizing:border-box}body{margin:0}main{margin:auto;max-width:1150px;padding:36px clamp(15px,4vw,60px) 70px}
header{border-top:7px solid #223c47;border-bottom:1px solid #929e97;padding:24px 0 20px}
.brand{font-weight:750;letter-spacing:.05em;text-transform:uppercase;font-size:.77rem}
h1,h2{font-family:Georgia,serif;font-weight:normal;line-height:1.12}h1{font-size:clamp(2.3rem,5vw,4.4rem);max-width:900px;margin:20px 0}
h2{font-size:1.8rem;margin:32px 0 14px}.summary{display:flex;gap:16px;flex-wrap:wrap;margin:0;font-variant-numeric:tabular-nums}
details{border-bottom:1px solid #b3b9af}summary{cursor:pointer;padding:15px 3px;line-height:1.5}
details[open]{background:#fffdf7}.row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr) minmax(0,1fr) minmax(0,1.2fr);gap:12px;align-items:baseline}
.row>*{min-width:0;overflow-wrap:anywhere}.row:before{content:'+';position:absolute}.row strong{padding-left:20px}
details[open]>.row:before{content:'−'}.status{font-size:.84rem;font-weight:650;color:#864017}.ok{color:#356457}
.detail{padding:0 20px 15px;overflow-wrap:anywhere;line-height:1.55}.detail ul{margin:.4em 0}.detail p{margin:.35em 0}
nav{display:flex;flex-wrap:wrap;gap:5px 18px;margin:15px 0}nav a{color:#264e5c}summary:focus-visible,a:focus-visible{outline:3px solid #207283;outline-offset:2px}
.witness{border-top:2px solid #436876}.witness summary{font-weight:650}.witness p{margin:7px 0}.detail a{display:inline-block;padding:.4em 0}.head{position:relative}.row.head:before{content:none}small{color:#405461}code{font-size:.9em}.notice{border-left:3px solid #a55a32;padding:.4em 1em}
@media(max-width:620px){main{padding-top:18px}.row{grid-template-columns:1fr 1fr;gap:2px 10px}.row span:nth-child(3){padding-left:20px}.summary{gap:6px 12px}h2{font-size:1.6rem}.head{display:none!important}.field{display:block!important;font-size:.72rem;color:#405461;font-weight:500}.row{row-gap:.55rem}}
.head{border-bottom:1px solid #89968c;font-size:.78rem;letter-spacing:.03em;font-weight:650;padding:8px 3px}.head:before{content:none}.head span:first-child{padding-left:20px}.field{display:none}
@media print{details::details-content{display:block;content-visibility:visible}details>.detail{display:block!important}body{background:white}.row{grid-template-columns:1fr 1.25fr 1fr 1.2fr}.head{display:grid!important}.field{display:none!important}main{max-width:none;padding:0}nav{display:none}details{break-inside:avoid}}
"""


def safe(value):
    return e(str(value), quote=True)


def asset_detail(p):
    meta = [(k, p[k]) for k in ("div_id","order","sequence","section","label","reel","frame","reproduction") if p[k]]
    detail = ["<p>" + " · ".join(safe(k)+" "+safe(v) for k,v in meta) + "</p>"]
    if "source_candidates" in p:
        candidates = ", ".join(safe(x) for x in p["source_candidates"]) or "None"
        detail.append("<p>Candidate sources · " + candidates + "</p><p>" +
                      ("May be extra in an optimal mapping." if p["may_be_extra"] else
                       "Assigned in every optimal mapping.") + "</p>")
    for a in p["assets"]:
        locs = ", ".join(safe(x["href"]) + " (" + safe(x["check"]) + ")" for x in a["locations"])
        detail.append("<p><code>"+safe(a["file_id"])+"</code> · "+safe(a["use"])+" · "+locs+"</p>")
    for link in p["logical"]:
        detail.append("<p>Logical · "+safe(" / ".join(link["path"]))+" · "+safe(", ".join(link["evidence"]))+"</p>")
    for reason in p["issues"]:
        detail.append('<p class="notice">'+safe(reason)+'</p>')
    return "".join(detail)


def mapping_section(report, pages):
    ids = report["source_order"]
    examples = report["examples"]
    if not report["complete"]:
        label = f"First {len(examples)} optimal mappings shown. Further mappings exist."
    elif len(examples) == 1:
        label = "One optimal mapping under the supplied metadata."
    else:
        label = f"All {len(examples)} optimal mappings."
    parts = ['<h2 id="mappings">Whole-issue mappings</h2><p>', label,
             ' Each option is one complete, order-preserving assignment. Compare an entire option at a time.</p>']
    for index, positions in enumerate(examples, 1):
        pairs = [(ident, pos) for ident, pos in zip(ids, positions) if pos is not None]
        linked = {pos for _, pos in pairs}
        extra = [str(p["position"]) for p in pages if p["position"] not in linked]
        unpaired = [safe(ident) for ident, pos in zip(ids, positions) if pos is None]
        parts.extend([f'<details class="witness"><summary>Mapping {index} · {len(pairs)} paired · ',
                      f'{len(unpaired)} unpaired sources · {len(extra)} extra deliveries</summary>',
                      '<div class="detail"><p><b>Pairs</b></p><ul>'])
        for ident, pos in pairs:
            parts.append(f'<li>{safe(ident)} → <a href="#d{pos}">Delivery {pos}</a></li>')
        parts.extend(['</ul><p><b>Unpaired sources</b> · ', ', '.join(unpaired) or 'None',
                      '</p><p><b>Extra deliveries</b> · ', ', '.join(extra) or 'None',
                      '</p></div></details>'])
    return "".join(parts)


def render(issue, rows):
    pages = issue["pages"]
    counts = Counter(r["status"] for r in rows)
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>',
             safe(issue["title"]), ' · SpreadLedger</title><style>',CSS,'</style></head><body><main><header><div class="brand">SpreadLedger / Issue collation</div><h1>',
             safe(issue["title"]), '</h1><p class="summary"><b>',str(len(pages)),
             ' delivery positions</b>',"".join("<span>"+str(n)+" "+safe(k.replace("_"," "))+"</span>" for k,n in counts.items()),
             '</p></header><nav><a href="#ledger">Collation</a>',
             '<a href="#mappings">Whole-issue mappings</a>' if rows else '',
             '<a href="#delivery">Delivery inventory</a><a href="#notices">Issue notices</a></nav><h2 id="ledger">Collation register</h2>']
    if not rows:
        parts.append("<p>Inventory only. No collation sheet supplied.</p>")
    if rows:
        parts.append('<div class="row head" aria-hidden="true"><span>Source ID</span><span>Printed identity</span><span>Assessment</span><span>Delivery position</span></div>')
    for r in rows:
        title = " · ".join(v for v in [r["section"], "p. "+r["label"] if r["label"] else ""] if v)
        status = r["status"]
        dest = ", ".join(str(v) for v in r["positions"])
        parts.extend(['<details><summary class="row"><strong><span class="field">Source ID</span>',safe(r["source_id"] or "—"),'</strong><span><span class="field">Printed identity</span>',
            safe(title or "Unlabelled"),'</span><span class="status ', 'ok' if status in {"matched","source_gap","blank_omitted"} else '', '">',
            '<span class="field">Assessment</span>',safe(status.replace("_"," ")),'</span><span><span class="field">Delivery position</span>',
            ("Possible delivery " if status == "ambiguous" else "Delivery ")+dest if dest else "No position",'</span></summary><div class="detail">',
            '<p>'+safe(r["note"])+'</p>' if r["note"] else '', '<p>',safe(" ".join(r["reasons"])),'</p>'])
        if status == "ambiguous":
            parts.append('<p><a href="#mappings">Compare whole-issue mappings</a></p>')
        for pos in r["positions"]:
            parts.append(f'<a href="#d{pos}">Inspect delivery {pos}</a> ')
        parts.append('</div></details>')
    if rows:
        parts.append(mapping_section(issue['mappings'], pages))
    parts.append('<h2 id="delivery">Delivery inventory</h2>')
    for p in pages:
        pos = p["position"]
        parts.extend([f'<details id="d{pos}"><summary>Position {pos} · ',safe(p["section"] or "Section unrecorded"),
                      ' · ',safe("printed "+p["label"] if p["label"] else "printed label unrecorded"),
                      f' · {len(p["assets"])} file records</summary><div class="detail">',asset_detail(p),'</div></details>'])
    parts.append('<h2 id="notices">Issue notices</h2>')
    for note in issue["notices"]:
        parts.append('<p class="notice">'+safe(note)+'</p>')
    if not issue["notices"]:
        parts.append("<p>No issue-level notices.</p>")
    return "".join(parts) + "</main></body></html>\n"

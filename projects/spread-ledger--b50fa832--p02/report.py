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
details[open]{background:#fffdf7}.row{display:grid;grid-template-columns:105px 1.2fr 1fr 1fr;gap:12px;align-items:baseline}
.row:before{content:'+';position:absolute}.row strong{padding-left:20px}
details[open]>.row:before{content:'−'}.status{font-size:.84rem;font-weight:650;color:#864017}.ok{color:#356457}
.detail{padding:0 20px 15px;overflow-wrap:anywhere;line-height:1.55}.detail ul{margin:.4em 0}.detail p{margin:.35em 0}
nav a{margin-right:1.2em;color:#264e5c}summary:focus-visible,a:focus-visible{outline:3px solid #207283;outline-offset:2px}
small{color:#405461}code{font-size:.9em}.notice{border-left:3px solid #a55a32;padding:.4em 1em}
@media(max-width:620px){main{padding-top:18px}.row{grid-template-columns:1fr 1fr;gap:2px 10px}.row span:nth-child(3){padding-left:20px}.summary{gap:6px 12px}h2{font-size:1.6rem}}
@media print{main{max-width:none;padding:0}nav{display:none}details{break-inside:avoid}}
"""


def safe(value):
    return e(str(value), quote=True)


def asset_detail(p):
    meta = [(k, p[k]) for k in ("div_id","order","sequence","section","label","reel","frame","reproduction") if p[k]]
    detail = ["<p>" + " · ".join(safe(k)+" "+safe(v) for k,v in meta) + "</p>"]
    for a in p["assets"]:
        locs = ", ".join(safe(x["href"]) + " (" + safe(x["check"]) + ")" for x in a["locations"])
        detail.append("<p><code>"+safe(a["file_id"])+"</code> · "+safe(a["use"])+" · "+locs+"</p>")
    for link in p["logical"]:
        detail.append("<p>Logical · "+safe(" / ".join(link["path"]))+" · "+safe(", ".join(link["evidence"]))+"</p>")
    for reason in p["issues"]:
        detail.append('<p class="notice">'+safe(reason)+'</p>')
    return "".join(detail)


def render(issue, rows):
    pages = issue["pages"]
    counts = Counter(r["status"] for r in rows)
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>',
             safe(issue["title"]), ' · SpreadLedger</title><style>',CSS,'</style></head><body><main><header><div class="brand">SpreadLedger / Issue collation</div><h1>',
             safe(issue["title"]), '</h1><p class="summary"><b>',str(len(pages)),
             ' delivery positions</b>',"".join("<span>"+str(n)+" "+safe(k.replace("_"," "))+"</span>" for k,n in counts.items()),
             '</p></header><p><nav><a href="#ledger">Collation</a><a href="#delivery">Delivery inventory</a><a href="#notices">Issue notices</a></nav></p><h2 id="ledger">Collation register</h2>']
    if not rows:
        parts.append("<p>Inventory only. No collation sheet supplied.</p>")
    for r in rows:
        title = " · ".join(v for v in [r["section"], "p. "+r["label"] if r["label"] else ""] if v)
        status = r["status"]
        dest = ", ".join(str(v) for v in r["positions"])
        parts.extend(['<details><summary class="row"><strong>',safe(r["source_id"] or "—"),'</strong><span>',
            safe(title or "Unlabelled"),'</span><span class="status ', 'ok' if status in {"matched","source_gap","blank_omitted"} else '', '">',
            safe(status.replace("_"," ")),'</span><span>', "Delivery "+dest if dest else "No position",'</span></summary><div class="detail">',
            '<p>'+safe(r["note"])+'</p>' if r["note"] else '', '<p>',safe(" ".join(r["reasons"])),'</p>'])
        for pos in r["positions"]:
            parts.append(f'<a href="#d{pos}">Inspect delivery {pos}</a> ')
        parts.append('</div></details>')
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

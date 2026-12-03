"""Self-contained print sheets. All show text is escaped before publication."""
from html import escape


CSS = """
@page {size:A4; margin:15mm}
*{box-sizing:border-box}
body{margin:0;background:#e6e8e3;color:#19251f;font:15px/1.35 Arial,"Noto Sans CJK SC",sans-serif}
main{width:min(100%,210mm);margin:18px auto}
section{background:white;padding:14mm 15mm 18mm;margin-bottom:18px}
header{border-top:5px solid #214d40;padding-top:8px}
.meta,.revision,.arrival{font-family:"Liberation Mono",monospace;font-size:.82em}
.meta{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 18px}
h1{font-family:Georgia,"Noto Serif CJK SC",serif;line-height:1.05;font-size:3em;letter-spacing:-.04em;margin:12px 0 5px}
.revision{margin:0 0 18px}
article{break-inside:avoid;border-top:1px solid #738178;padding:8px 0 10px;display:grid;grid-template-columns:7.6em 1fr;gap:12px}
aside time{display:block;font:bold 1.1em/1.3 "Liberation Mono",monospace}
aside span{display:block;color:#394b42}
article h2{font-size:1.11em;margin:2px 0 4px;overflow-wrap:anywhere}
p{margin:3px 0;overflow-wrap:anywhere}
.station{font-size:.82em;font-weight:bold;letter-spacing:.035em;text-transform:uppercase;color:#214d40}
.action{font-weight:bold}
.arrival{margin-top:5px;color:#36493e}
.tight{font-weight:bold;color:#7a321e}
footer{border-top:2px solid #214d40;padding-top:7px;font-size:.82em}
@media print{
body,main{background:white;width:auto;margin:0}
body{font-size:10.5pt}
section{padding:0;margin:0;break-before:page}
section:first-child{break-before:auto}
header{break-after:avoid}
}
@media screen and (max-width:520px){
main{margin:0 auto}section{padding:18px 14px}article{grid-template-columns:5.7em 1fr;gap:7px}
h1{font-size:2.4em}
}
"""


def render(plan):
    from wardrobe import clock
    spec = plan['inputs']['venue']
    esc = escape
    by_id = {j['id']:j for j in plan['calls']}
    title = esc(spec['show'])
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>{title} · Wardrobe tracks</title><style>{CSS}</style><main>']
    for i, stops in enumerate(plan['tracks'],1):
        parts.append(f'<section><header><div class="meta"><strong>{title}</strong><span>WARDROBE / RUN CREW</span></div>'
                     f'<h1>Dresser {i:02}</h1><p class="revision">{esc(spec["revision"])} · {plan["serial"][:12]} · '
                     f'{len(stops)} duties</p></header>')
        if not stops:
            parts.append('<p>No duties assigned to this dresser in this revision.</p>')
        for stop in stops:
            j = by_id[stop['call']]
            place = j['from'] if j['from']==j['to'] else j['from']+' → '+j['to']
            parts.append(f'<article><aside><time>{clock(j["start"])}</time><span>to {clock(j["end"])}</span>'
                         f'<span>{esc(j["id"])}</span></aside><div><div class="station">{esc(place)}</div>'
                         f'<h2>{esc(j["actor"] or "Wardrobe transfer")} · {esc(j["scene"])}</h2>'
                         f'<p>{esc(j["cue_in"])} → {esc(j["cue_out"])}</p>'
                         f'<p class="action">{esc(stop["duty"])}</p>')
            for label,items in [('Off',j['off']),('On',j['on']),('Carry',j['carry'])]:
                if items:
                    parts.append(f'<p><b>{label}</b> &nbsp;{esc(" / ".join(items))}</p>')
            if j['carry']:
                parts.append(f'<p>Carry via {esc(" → ".join(j["carry_path"]))} · {j["carry_walk"]}s walk</p>')
            leg = stop['arrival']
            if leg:
                style = 'arrival tight' if leg['slack']==0 else 'arrival'
                parts.append(f'<p class="{style}">From previous · {esc(" → ".join(leg["path"]))} · '
                             f'{leg["walk"]}s walk · {leg["slack"]}s spare</p>')
            else:
                parts.append(f'<p class="arrival">Start preset at {esc(j["from"])}</p>')
            parts.append('</div></article>')
        parts.append(f'<footer>Dresser {i:02} · {title} · {esc(spec["revision"])} · {plan["serial"][:12]}</footer></section>')
    if not plan['tracks']:
        parts.append(f'<section><header><h1>{title}</h1></header><p>All calls are self-dressed. No crew tracks.</p></section>')
    return ''.join(parts)+'</main></html>\n'

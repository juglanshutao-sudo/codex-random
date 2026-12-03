from collections import Counter
from html import escape as h
from .relay import LINES, STANZAS, WORD_KEYS


def plaintext(b):
    blocks = []
    for s in STANZAS:
        blocks.append('\n'.join(b['fields'][k] for k in LINES if k.startswith(s + '.')))
    return b['title'] + '\n\n' + '\n\n'.join(blocks) + '\n'


def printed(b):
    counts = Counter(a for k in LINES for a in b['credits'][k])
    byline = ' · '.join(h(a) for a in counts)
    sections = []
    for s in STANZAS:
        lines = [(k, h(b['fields'][k])) for k in LINES if k.startswith(s + '.')]
        sections.append(f'<section><h3>{s if s != "VII" else "Envoi"}</h3><div>' +
                        ''.join(f'<p data-slot="{k}">{line}</p>' for k, line in lines) + '</div></section>')
    pages = []
    for i, body in enumerate([sections[:3], sections[3:]]):
        title = h(b['title'])
        terms = ' · '.join(h(b['fields'][k]) for k in WORD_KEYS)
        heading = (f'<header><span class="type">Sestina Relay</span><span>Reading edition</span></header>'
                   f'<h1>{title}</h1><address>{byline}</address>' if i == 0 else
                   f'<header><span class="type">{title}</span><span>Continued</span></header>')
        note = terms if i == 0 else 'Envoi · ' + h(b['fields']['envoi.profile'].replace('-', ' / '))
        pages.append(f'<article>{heading}<main>{"".join(body)}</main><footer><span>{note}</span>'
                     f'<b>{"I–III" if i == 0 else "IV–Envoi"}</b></footer></article>')
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(b["title"])}</title>
<style>
@page {{ size:A5 portrait; margin:12mm 13mm 14mm;
@bottom-left {{ content:"Sestina Relay"; font:8pt Arial,sans-serif; color:#535348 }}
@bottom-right {{ content:counter(page) " / " counter(pages); font:8pt Arial,sans-serif; color:#535348 }} }}
* {{ box-sizing:border-box }} body {{ margin:0; background:#dedcd5; color:#24251f;
font-family:"Iowan Old Style","Palatino Linotype","Book Antiqua","Liberation Serif",Georgia,serif }}
article {{ background:#fffcf3; width:148mm; min-height:210mm; margin:16px auto;
padding:12mm 13mm 9mm; display:flex; flex-direction:column }}
header,footer {{ display:flex; justify-content:space-between; gap:12px; align-items:baseline;
font:8pt/1.4 "DejaVu Sans",Arial,sans-serif;color:#534e41; }}
header {{ padding-bottom:2.5mm; border-bottom:1px solid #787365 }}
.type {{ font-weight:bold; color:#184d4b }}
h1 {{ color:#184d4b; font-weight:normal; font-size:32pt; letter-spacing:-1pt; line-height:1.08;
margin:8mm 0 1.5mm; overflow-wrap:anywhere }} address {{font-size:11pt; color:#675644}}
main {{ margin:7mm 0 4mm }} section {{ display:grid;grid-template-columns:13mm 1fr;
margin-bottom:5mm; break-inside:avoid }} article:nth-child(2) section {{margin-bottom:7mm}}
h3 {{ font:italic 9pt Georgia,serif; color:#865534; margin:1mm 0 0 }}
p {{ font-size:11pt; margin:0; line-height:1.45; white-space:pre-wrap; overflow-wrap:anywhere }}
footer {{ border-top:1px solid #9f998a; padding-top:2.5mm; margin-top:auto }}
footer b {{ white-space:nowrap }} @media screen and (max-width:580px) {{article {{ width:100%; min-height:0;
padding:22px 16px; margin:8px auto }} section {{grid-template-columns:39px 1fr}} }}
@media print {{body {{background:white}} article {{display:block; width:auto; min-height:0;
margin:0; break-after:page; padding:0; background:white }} article:last-child {{break-after:auto}}
section {{display:block; margin-left:13mm}} section h3 {{display:none}}
p {{position:relative; break-inside:avoid}} p::before {{content:attr(data-slot); position:absolute; left:-13mm; top:0.45mm;
font:7pt/1.35 Arial,sans-serif; color:#815c44}} footer {{ margin-top:5mm }}
* {{ print-color-adjust:exact; -webkit-print-color-adjust:exact }} }}
</style><body>{''.join(pages)}</body></html>'''

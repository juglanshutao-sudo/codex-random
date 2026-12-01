"""Self-contained paper and screen edition. User text is escaped at each insertion."""
from html import escape as h


CSS = """
* { box-sizing: border-box }
:root { --ink:#24251e; --label:#58594e; --mark:#79412f; --rule:#bebdaf }
body { margin:0; background:#dcdcd3; color:var(--ink); font:16px/1.5 Georgia,"Noto Serif CJK SC",serif }
.sheet { max-width:810px; min-height:860px; margin:28px auto; padding:48px 56px 38px; background:#fffef8;
 border:1px solid #c7c6ba; overflow-wrap:anywhere }
header,footer,.heading,.label,.range,.key,.source { font-family:Arial,"Noto Sans CJK SC",sans-serif }
header,footer { display:flex; justify-content:space-between; gap:12px; align-items:baseline }
header { border-bottom:2px solid var(--ink); padding-bottom:10px; font-size:12px }
header b,.heading,.label,.key { font-size:10px; font-weight:700; letter-spacing:.11em; text-transform:uppercase }
header b { font-size:13px; color:var(--ink); white-space:nowrap }
.source { color:var(--label); text-align:right }
.identity { margin:30px 0 24px }
.heading { color:var(--mark); margin:0 0 6px }
h1 { font-weight:normal; font-size:clamp(37px,6vw,62px); letter-spacing:-.045em; line-height:1.05; margin:0 }
h2 { margin:0; font:700 18px/1.3 Arial,"Noto Sans CJK SC",sans-serif; letter-spacing:-.018em }
.scenehead { border-top:1px solid var(--ink); padding:13px 0 16px; border-bottom:1px solid var(--rule) }
.scenehead .key { display:flex; align-items:baseline; gap:14px; color:var(--label); margin-bottom:4px }
.beat { padding:17px 0 19px; border-bottom:1px solid var(--rule); break-inside:avoid }
.beat:last-child { border-bottom:0 }
.voice { border-left:3px solid var(--ink); padding:1px 0 2px 14px; min-width:0 }
.cue { margin:0 0 12px; border-left:1px dashed #979789; color:#45463e }
.together { border-left:3px double #6c6e60 }
.caption { display:flex; align-items:baseline; flex-wrap:wrap; gap:5px 10px; font:600 13px/1.3 Arial,"Noto Sans CJK SC",sans-serif }
.label { color:var(--mark); letter-spacing:.06em }
.cue .label,.together .label,.range { color:var(--label) }
.range { font-size:11px; font-weight:400; white-space:nowrap }
.line { white-space:pre-wrap; font-size:20px; line-height:1.4; margin:3px 0 0 }
.cue .line { font-size:16px }
.direction { font-size:16px; font-style:italic; color:var(--label) }
.pair { display:grid; grid-template-columns:1fr 1fr; gap:15px }
.sync { color:var(--mark); margin:0 0 8px }
footer { border-top:2px solid var(--ink); padding-top:10px; margin-top:18px; font-size:11px; color:var(--label) }
@media(max-width:640px) {
 .sheet { padding:22px 18px; margin:0 0 12px; min-height:0; border:0 }
 .identity { margin:22px 0 18px }
 .pair { grid-template-columns:1fr; gap:9px }
 .line { font-size:18px } header { flex-wrap:wrap } .source { text-align:left }
}
@page { size:A4; margin:17mm 16mm }
@media print {
 body { background:white; font-size:11pt }
 .sheet { border:0; min-height:0; max-width:none; margin:0; padding:0; background:white; break-after:page }
 .sheet:last-child { break-after:auto }
 header,.scenehead,h1,h2,.caption,.sync { break-after:avoid }
 h1 { font-size:36pt } .identity { margin:6mm 0 }
 .pair { display:grid; grid-template-columns:1fr 1fr }
 .line { font-size:13pt } .cue .line,.direction { font-size:11pt }
 footer { break-inside:avoid }
}
"""


def span(numbers):
    if len(numbers) == 1:
        return f"L{numbers[0]}"
    return f"L{numbers[0]}–{numbers[-1]}"


def voice_view(v):
    purpose = v["purpose"]
    label = {"cue": "Cue", "role": "Your line", "together": "Other voice"}[purpose]
    # Cue bodies may omit text between the speaker declaration and the actual prompt.
    rows = v["lines"]
    citation = span([line["line"] for line in rows])
    output = [f'<div class="voice {purpose}"><div class="caption"><span class="label">{label}</span>',
              f'<strong>{h(v["speaker"])}</strong><span class="range">{citation}</span></div>']
    for row in rows:
        output.append(f'<p class="line {row["kind"]}" data-line="{row["line"]}">{h(row["text"])}</p>')
    return "".join(output) + "</div>"


def beat_view(beat):
    cues, voices = beat["cues"], beat["voices"]
    output = ['<div class="beat">']
    if len(cues) == 2:
        output.append('<p class="key sync">Simultaneous cue</p><div class="pair">')
    output.extend(voice_view(v) for v in cues)
    if len(cues) == 2:
        output.append('</div>')
    if len(voices) == 2:
        output.append('<p class="key sync">Speak together</p><div class="pair">')
    output.extend(voice_view(v) for v in voices)
    if len(voices) == 2:
        output.append('</div>')
    return "".join(output) + '</div>'


def render(index):
    role = h(index["role"])
    source = h(index["source"])
    sections = []
    for i, page in enumerate(index["pages"], 1):
        sections.append(f"""<article class="sheet" aria-label="Scene {h(page['scene'])}">
<header><b>REHEARSAL SIDES</b><span class="source">{source}</span></header>
<div class="identity"><p class="heading">Actor’s copy</p><h1>{role}</h1></div>
<div class="scenehead"><div class="key"><span>Scene {h(page['scene'])}</span>
<span class="range">Heading · L{page['line']}</span></div><h2>{h(page['heading'])}</h2></div>
<section aria-label="Rehearsal dialogue">{''.join(beat_view(b) for b in page['beats'])}</section>
<footer><span>L = source line · Draft {index['sha256'][:8]}</span>
<span>Scene sheet {i} / {len(index['pages'])}</span></footer></article>""")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{role} — Rehearsal sides</title><style>{CSS}</style></head><body><main>{''.join(sections)}</main></body></html>
"""

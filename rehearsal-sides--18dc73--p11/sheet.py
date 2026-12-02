"""Self-contained paper and screen edition. User text is escaped at each insertion."""
from html import escape as h
from itertools import zip_longest
from unicodedata import east_asian_width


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
.empty { font:italic 13px Georgia,serif; color:var(--label) }
.loc { display:block; color:var(--label); font:11px/1.4 Arial,sans-serif; margin:4px 0 2px; white-space:normal }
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
@page {
 size:A4; margin:19mm 16mm 17mm;
 @top-left { font: bold 9pt Arial, sans-serif; vertical-align:middle }
 @top-right { content:"Page " counter(page) " / " counter(pages); font:9pt Arial,sans-serif }
 @bottom-left { font:9pt Arial,sans-serif }
}
@media print {
 body { background:white; font-size:11pt }
 .sheet { border:0; min-height:0; max-width:none; margin:0; padding:0; background:white; break-after:page }
 .sheet:last-child { break-after:auto }
 header,.scenehead,h1,h2,.caption,.sync { break-after:avoid }
 h1 { font-size:36pt } .identity { margin:6mm 0 }
 .pair { display:grid; grid-template-columns:1fr 1fr }
 .line { font-size:13pt } .cue .line,.direction { font-size:11pt }
 footer { display:none }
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
    citation = span([line["line"] for line in rows]) if rows else ""
    output = [f'<div class="voice {purpose}"><div class="caption"><span class="label">{label}</span>',
              f'<strong>{h(v["speaker"])}</strong><span class="range">{citation}</span></div>']
    if not rows:
        output.append('<p class="empty">Voice finished</p>')
    for row in rows:
        locator = ""
        if "start" in row:
            locator = (f'<small class="loc">L{row["line"]} · '
                       f'chars {row["start"]}–{row["end"]}</small>')
        output.append(f'<p class="line {row["kind"]}" data-line="{row["line"]}">'
                      f'{locator}<span class="verbatim">{h(row["text"])}</span></p>')
    return "".join(output) + "</div>"


def row_fragments(row, columns, budget=8):
    """Break only overlong source rows. Bounds index the original visible string."""
    text = row["text"]
    max_units = columns * budget
    start = 0
    while start < len(text):
        units = 0
        last_space = None
        end = start
        while end < len(text):
            char = text[end]
            width = 2 if east_asian_width(char) in ("F", "W") else 1
            if units + width > max_units:
                break
            units += width
            end += 1
            if char.isspace():
                last_space = end
        if end < len(text) and last_space and last_space - start >= (end - start) // 2:
            end = last_space
        fragment = dict(row, text=text[start:end])
        if end < len(text) or start:
            fragment.update(start=start + 1, end=end)
        # Conservatively budget a full slice when a partial source row is emitted.
        cost = budget if "start" in fragment else max(1, (units + columns - 1) // columns)
        yield fragment, cost
        start = end


def voice_parts(voice, columns):
    rows = []
    cost = 0
    for row in voice["lines"]:
        for fragment, weight in row_fragments(row, columns):
            if cost + weight > 8 and rows:
                yield dict(voice, lines=rows)
                rows, cost = [], 0
            rows.append(fragment)
            cost += weight
    if rows:
        yield dict(voice, lines=rows)


def group_parts(voices):
    if not voices:
        return []
    columns = 26 if len(voices) == 2 else 56
    parts = [voice_parts(v, columns) for v in voices]
    return [[part if part else dict(v, lines=[]) for v, part in zip(voices, row)]
            for row in zip_longest(*parts)]


def voice_group(voices, is_cue, is_continued):
    if not voices:
        return ""
    if len(voices) == 1:
        group_label = "Cue continued" if is_cue else "Speech continued"
        label = f'<p class="key sync">{group_label}</p>' if is_continued else ""
        return label + voice_view(voices[0])
    label = "Simultaneous cue" if is_cue else "Speak together"
    if is_continued:
        label += " · continued"
    return (f'<p class="key sync">{label}</p><div class="pair">'
            + "".join(voice_view(v) for v in voices) + "</div>")


def beat_view(beat):
    cues = group_parts(beat["cues"])
    voices = group_parts(beat["voices"])
    sections = []
    for i, part in enumerate(cues[:-1]):
        sections.append(voice_group(part, True, i > 0))
    for i, part in enumerate(voices):
        # Keep the final cue and first actor response together whenever possible.
        prefix = voice_group(cues[-1], True, len(cues) > 1) if i == 0 and cues else ""
        sections.append(prefix + voice_group(part, False, i > 0))
    return "".join(f'<div class="beat">{section}</div>' for section in sections)


def css_string(text):
    # Escaping each code point also keeps arbitrary script text out of the style tag.
    return '"' + "".join(f"\\{ord(char):x} " for char in text) + '"'


def print_page_rule(i, role, scene, fingerprint):
    top = css_string(f"{role}  |  Scene {scene}")
    bottom = css_string(f"Draft {fingerprint[:8]}  |  L = source line")
    return (f"@page side{i} {{ @top-left {{ content:{top} }} "
            f"@bottom-left {{ content:{bottom} }} }} "
            f"@media print {{ .scene-{i} {{ page:side{i} }} }}")


def render(index):
    role = h(index["role"])
    source = h(index["source"])
    sections = []
    rules = []
    for i, page in enumerate(index["pages"], 1):
        rules.append(print_page_rule(i, index["role"], page["scene"], index["sha256"]))
        sections.append(f"""<article class="sheet scene-{i}" aria-label="Scene {h(page['scene'])}">
<header><b>REHEARSAL SIDES</b><span class="source">{source}</span></header>
<div class="identity"><p class="heading">Actor’s copy</p><h1>{role}</h1></div>
<div class="scenehead"><div class="key"><span>Scene {h(page['scene'])}</span>
<span class="range">Heading · L{page['line']}</span></div><h2>{h(page['heading'])}</h2></div>
<section aria-label="Rehearsal dialogue">{''.join(beat_view(b) for b in page['beats'])}</section>
<footer><span>L = source line · Draft {index['sha256'][:8]}</span>
<span>Scene sheet {i} / {len(index['pages'])}</span></footer></article>""")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{role} — Rehearsal sides</title><style>{CSS}{"".join(rules)}</style></head><body><main>{''.join(sections)}</main></body></html>
"""

"""Self-contained printable rehearsal sheets, with the same chords as the two files."""
import re
from html import escape
from pathlib import Path
from chordbook import BRACKET, COMMENTS, parse


def pretty(text):
    return text.replace("#", "♯").replace("b", "♭")


def instrumental_line(raw):
    """Keep a measure together, with chords and beat marks on one baseline."""
    measures, measure = [], []
    tokens = re.findall(r"\[[^\]]+\]|:\|:|:\||\|:|\|\||\||[^\s\[|:]+|:", raw)
    has_content = False
    for token in tokens:
        if token.startswith("["):
            symbol = token[1:-1]
            label = symbol[1:] if symbol.startswith("*") else pretty(symbol)
            measure.append("<b>" + escape(label) + "</b>")
            has_content = True
        else:
            if token == "|:" and has_content:
                measures.append(measure)
                measure, has_content = [], False
            measure.append("<span>" + escape(token) + "</span>")
            if "|" in token and token != "|:" and has_content:
                measures.append(measure)
                measure, has_content = [], False
            elif "|" not in token:
                has_content = True
    if measure:
        measures.append(measure)
    return '<div class="line instrumental">' + "".join(
        '<span class="measure">' + " ".join(items) + '</span>' for items in measures
    ) + '</div>'


def lyric_line(raw):
    if BRACKET.search(raw) and re.fullmatch(r"[|:\s%./–—-]*", BRACKET.sub("", raw)):
        return instrumental_line(raw)
    # Unbreakable chord/syllable cells carry the chord through a line wrap.
    pieces = []
    matches = list(BRACKET.finditer(raw))
    segments = [("", raw[:matches[0].start()] if matches else raw)]
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(raw)
        segments.append((match[1], raw[match.end():end]))
    for symbol, lyric in segments:
        words = re.findall(r"\s+|\S+", lyric)
        if not words and symbol:
            words = [""]
        for word in words:
            if symbol.startswith("*"):
                label = symbol[1:]
            else:
                label = pretty(symbol) if symbol else ""
            pieces.append('<span class="cell"><b>' + escape(label) + '</b><span>' + escape(word) + '</span></span>')
            symbol = ""
    return '<div class="line">' + "".join(pieces) + '</div>'


def sheet(song, role, concert_key):
    meta = song.meta
    role_name = "Concert chart" if role == "concert" else "Guitar chart"
    performer = "Keys · Bass" if role == "concert" else "Capo guitar"
    heading = escape(meta.get("title") or "Untitled chart")
    fields = [("Sounding key", pretty(str(concert_key))), ("Written key", pretty(str(song.key))),
              ("Capo", f"Fret {song.capo}" if song.capo else "Open")]
    if meta.get("time"):
        fields.append(("Time", meta["time"]))
    if meta.get("tempo"):
        fields.append(("Tempo", meta["tempo"]))
    summary = "".join(f"<div><dt>{escape(name)}</dt><dd>{escape(value)}</dd></div>" for name, value in fields)
    body = []
    for line in song.lines:
        if line.kind == "lyric":
            body.append(lyric_line(line.raw))
        elif line.kind.startswith("start_of_"):
            name = line.value or line.kind.split("_of_")[1].capitalize()
            body.append("<h3>" + escape(name) + "</h3>")
        elif line.kind in COMMENTS:
            body.append('<div class="cue">' + lyric_line(line.value) + '</div>')
        elif line.kind == "blank" and body and body[-1] != '<div class="space"></div>':
            body.append('<div class="space"></div>')
    credits = " · ".join(meta[k] for k in ("artist", "composer", "arranger") if meta.get(k))
    return f'''<article id="{role}"><header><div class="part">{role_name} <span>／ {performer}</span></div>
<h1>{heading}</h1><p>{escape(credits)}</p><dl>{summary}</dl></header>
<div class="music">{''.join(body)}</div><footer><span>{role_name}</span><a href="{role}.cho" download>Download .cho ↓</a></footer></article>'''


def make_page(concert_text, guitar_text):
    concert, guitar = parse(concert_text), parse(guitar_text)
    style = Path(__file__).with_name("page.css").read_text(encoding="utf-8")
    title = escape(concert.meta.get("title") or "Untitled chart")
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Capo Bandbook</title>
<style>{style}</style><body><nav aria-label="Chart controls"><div class="brand"><i aria-hidden="true">♬</i> Capo Bandbook</div>
<div class="actions"><label for="view">Show</label> <select id="view"><option value="both">Both parts</option><option value="concert">Concert only</option><option value="guitar">Guitar only</option></select>
<button type="button" onclick="window.print()">Print sheets</button></div></nav>
<main>{sheet(concert, "concert", concert.key)}{sheet(guitar, "guitar", concert.key)}</main>
<script>const view=document.querySelector('#view');function show(){{document.body.dataset.view=view.value}}view.addEventListener('change',show);show()</script></body></html>'''

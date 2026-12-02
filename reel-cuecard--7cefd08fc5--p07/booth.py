"""Local-only projection booth interface, powered by cuecard.parse."""
import argparse
from fractions import Fraction
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from cuecard import CardError, LABELS, LIMIT, STANDARD, parse, stamp

ROOT = Path(__file__).resolve().parent

def e(value):
    return escape(str(value), quote=True)

def reel_html(r):
    rows = []
    for m in r["markers"]:
        standard = m["scope"] == STANDARD
        description = m["annotation"] or (LABELS.get(m["label"], "Unknown standard label") if standard else m["scope"])
        second = "Standard scope" if standard else m["scope"]
        w = m["wall"]
        dt = ""
        if w:
            shift = "+%d day" % w["day"] if w["day"] else ""
            dt = f'<small>{e(w["date"] or "")} {shift}</small>'
        rows.append(f"""<tr>
<td data-col="Marker"><b>{e(m['label'])}</b><small>{e(description)}</small></td>
<td data-col="Composition">{e(m['composition_time'])}</td>
<td data-col="Show clock" class="clock">{e(w['time']) if w else '—'}{dt}</td>
<td data-col="Source unit">{e(m['picture_unit'])}</td>
<td data-col="Cue details"><details><summary>Inspect</summary><p>{e(second)}<br>Marker unit {m['marker_offset']} · origin {m['marker_entry']} · rate {e(m['marker_rate'])}<br>Reel +{e(m['reel_seconds'])} s</p></details></td>
</tr>""")
    if not rows:
        rows.append('<tr><td colspan="5">No playable cues</td></tr>')
    return f"""<section class="reel"><header><div class="reel-no">REEL <strong>{r['index']:02}</strong></div>
<div><h2>{e(r['name'])}</h2><p>In {e(stamp(Fraction(r['start_seconds'])))} &nbsp; / &nbsp; Length {e(stamp(Fraction(r['duration_seconds'])))}</p></div></header>
<table><thead><tr><th>Marker</th><th>Composition</th><th>Show clock</th><th>Source unit</th><th>Cue details</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<details class="trace"><summary>Reel source and trim</summary><p>Reel {e(r['id'])}<br>Picture {e(r['picture_id'])}<br>
{r['picture_duration']} units from {r['duration_basis']}, source in {r['picture_entry']}, native length {r['picture_intrinsic']}, edit rate {e(r['picture_rate'])}.</p></details></section>"""

def sheet(card):
    count = sum(len(r["markers"]) for r in card["reels"])
    notes = ''.join(f'<li><b>{("Reel "+str(n["reel"])) if n["reel"] else "Playlist"}</b> &nbsp;{e(n["message"])}</li>' for n in card['diagnostics'])
    return f"""<div class="sheethead"><div><p class="eyebrow">Projection cue sheet</p><h1>{e(card['title'])}</h1>
<p class="identity">{e(card['cpl_id'])}</p></div><div class="stats"><b>{e(card['duration_time'])}</b><small>{len(card['reels'])} reels · {count} cues</small></div></div>
<p class="subline">First frame &nbsp; <b>{e(card['show_start'] or 'Show clock unset')}</b></p>
{''.join(reel_html(r) for r in card['reels'])}
{('<aside><h2>Check before show</h2><ul>'+notes+'</ul></aside>') if notes else ''}"""

def shell(title, body):
    css = (ROOT / "booth.css").read_text()
    return f'<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><style>{css}</style><body><main>{body}</main></body></html>'

def report_page(card):
    return shell(card["title"], sheet(card))

FORM = """<form id="controls"><div class="field"><label for="cpl">Composition playlist</label>
<input type="file" accept=".xml,application/xml,text/xml" id="cpl"><small>Leave empty to use the rehearsal CPL.</small></div>
<div class="field"><label for="start">First frame / local time</label><input id="start" value="23:59:53" placeholder="HH:MM:SS">
<label class="check"><input type="checkbox" id="legacy"> Legacy marker trim</label></div>
<div class="actions"><button>Build cue sheet</button><button type="button" id="print">Print</button><button type="button" id="json">JSON</button></div>
</form><p id="state" role="status"></p><article id="result"></article>"""
SCRIPT = """
const form = document.querySelector('form'), result = document.querySelector('#result'), state = document.querySelector('#state');
let data, sequence = 0;
async function render(event) {
  if (event) event.preventDefault();
  const ticket = ++sequence;
  result.replaceChildren(); data = null; state.textContent = 'Reading playlist…';
  const file = document.querySelector('#cpl').files[0];
  const query = new URLSearchParams({start: document.querySelector('#start').value.trim(), legacy: document.querySelector('#legacy').checked ? '1' : '0'});
  try {
    const response = await fetch('/card?' + query, {method:'POST', body: file || null});
    const reply = await response.json();
    if (ticket !== sequence) return;
    if (!response.ok) throw new Error(reply.error);
    data = reply.card; result.innerHTML = reply.html;
    state.textContent = file ? 'Loaded ' + file.name : 'Rehearsal CPL loaded';
  } catch(error) { if (ticket === sequence) state.textContent = error.message; }
}
form.addEventListener('submit', render);
form.addEventListener('input', () => { sequence++; data = null; result.replaceChildren(); state.textContent = 'Inputs changed. Build the cue sheet.'; });
document.querySelector('#print').addEventListener('click', () => { if(data) print(); else state.textContent='Build the cue sheet first.'; });
document.querySelector('#json').addEventListener('click', () => {
  if(!data) { state.textContent='Build the cue sheet first.'; return; }
  const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
  const link = document.createElement('a'); link.href=url; link.download='cue-sheet.json'; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}); render();
"""

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, kind, data):
        body = data.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.reply(200, "text/html", shell("Reel Cuecard", '<nav>Reel Cuecard <span>Projection booth</span></nav>'+FORM+'<script>'+SCRIPT+'</script>'))

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/card":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= LIMIT:
                raise CardError("CPL exceeds 4 MiB")
            query = parse_qs(url.query)
            data = self.rfile.read(length) if length or self.headers.get("Content-Type") else (ROOT / "examples/midnight.xml").read_bytes()
            card = parse(data, query.get("start", [""])[0], query.get("legacy", ["0"])[0] == "1")
            self.reply(200, "application/json", json.dumps(dict(card=card, html=sheet(card))))
        except ValueError as error:
            self.reply(400, "application/json", json.dumps({"error": str(error)}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    server = ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Handler)
    print(f"Open http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

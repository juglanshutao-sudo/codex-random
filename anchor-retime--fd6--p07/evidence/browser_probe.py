"""Open both captions as native text tracks and verify Chromium's cue model."""
import base64
import json
from pathlib import Path
import re
import shutil
import subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BROWSER = shutil.which("chromium") or shutil.which("google-chrome")
if not BROWSER:
    raise SystemExit("Chromium required for the optional native-player check")
fixtures = [ROOT / "examples/river.vtt", ROOT / "evidence/river-release.vtt"]
sources = ["data:text/vtt;base64," + base64.b64encode(p.read_bytes()).decode() for p in fixtures]

page = """<!doctype html><meta charset="utf-8"><pre id="result">pending</pre>
<script>
async function readTrack(src) {
  const video = document.createElement('video');
  document.body.appendChild(video);
  const track = document.createElement('track');
  const ready = new Promise((resolve, reject) => {
    track.onload = resolve;
    track.onerror = () => reject(new Error('text track failed'));
  });
  track.kind = 'subtitles';
  track.src = src;
  video.appendChild(track);
  track.track.mode = 'hidden';
  await ready;
  return Array.from(track.track.cues, cue => {
    const nodes = document.createTreeWalker(cue.getCueAsHTML(), NodeFilter.SHOW_ALL);
    const inline = [];
    for (let n = nodes.nextNode(); n; n = nodes.nextNode())
      if (n.nodeType === Node.PROCESSING_INSTRUCTION_NODE) inline.push(n.data);
    return {id:cue.id, start:Math.round(cue.startTime*1000), end:Math.round(cue.endTime*1000),
            text:cue.text, align:cue.align, line:cue.line, position:cue.position, inline};
  });
}
Promise.all(SOURCES.map(readTrack))
 .then(x => document.querySelector('#result').textContent = JSON.stringify(x))
 .catch(e => document.querySelector('#result').textContent = String(e));
</script>""".replace("SOURCES", json.dumps(sources))
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=BROWSER, headless=True,
                                      args=["--disable-dev-shm-usage", "--disable-background-networking"])
    tab = browser.new_page()
    tab.set_content(page)
    tab.wait_for_function("document.querySelector('#result').textContent !== 'pending'", timeout=10000)
    source, output = json.loads(tab.locator("#result").inner_text())
    browser.close()

assert [(c['start'], c['end']) for c in source] == [(0,3600),(4000,8600),(8000,10500),(10500,12000)]
assert [(c['start'], c['end']) for c in output] == [(1000,5500),(6000,11100),(10500,13000),(13000,14500)]
assert [c['id'] for c in output] == ["departure", "over-the-cut", "response", ""]
for before, after in zip(source, output, strict=True):
    assert all(before[k] == after[k] for k in ('id','align','line','position'))
    assert re.sub(r'<[0-9:.]+>', '<T>', before['text']) == re.sub(r'<[0-9:.]+>', '<T>', after['text'])
assert [c['inline'] for c in output] == [[], ['00:00:07.500','00:00:08.500','00:00:09.900'], ['00:00:11.500'], []]
version = subprocess.check_output([BROWSER, "--version"], text=True).strip()
print(json.dumps(dict(browser=version, sources=[p.name for p in fixtures], cues=[source, output]), indent=2))

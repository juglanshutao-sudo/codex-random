"""Play shipped recordings in Chromium and measure a short window of decoded audio."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
RECORDINGS = {
    "P10": ("tilt-rain--3a62--p10/demo/suite.flac", "audio/flac"),
    "P11": ("two-hand-foley--3a62--p11/demo/rehearsal.wav", "audio/wav"),
}
PAGE = """<!doctype html><meta charset="utf-8"><title>Playback check</title>
<audio controls preload="auto" ></audio>"""


def check(browser, path, mime):
    data = path.read_bytes()
    page = browser.new_page()
    def serve(route):
        if route.request.url.endswith("/recording"):
            return route.fulfill(status=200, content_type=mime, body=data)
        return route.fulfill(status=200, content_type="text/html", body=PAGE)
    page.route("https://recording.test/**", serve)
    try:
        page.goto("https://recording.test/index")
        measured = page.evaluate("""async () => {
          const audio = document.querySelector('audio');
          const file = await (await fetch('/recording')).blob();
          const playbackUrl = URL.createObjectURL(file);
          const loaded = new Promise((ok, fail) => {
            audio.addEventListener('canplay', ok, {once:true});
            audio.addEventListener('error', fail, {once:true});
          });
          audio.src = playbackUrl;
          await loaded;
          const ctx = new AudioContext();
          const src = ctx.createMediaElementSource(audio);
          const analyser = ctx.createAnalyser();
          src.connect(analyser).connect(ctx.destination);
          await ctx.resume();
          await audio.play();
          const samples = new Float32Array(analyser.fftSize);
          const windows = [];
          for (const fraction of [0.175, 0.40, 0.68, 0.85]) {
            await new Promise(resolve => {
              audio.addEventListener('seeked', resolve, {once:true});
              audio.currentTime = audio.duration * fraction;
            });
            const start = audio.currentTime;
            let maxRms = 0;
            for (let i=0; i<8; i++) {
              await new Promise(resolve => setTimeout(resolve, 66));
              analyser.getFloatTimeDomainData(samples);
              const energy = samples.reduce((sum, x) => sum+x*x, 0) / samples.length;
              maxRms = Math.max(maxRms, Math.sqrt(energy));
            }
            windows.push({start, advanced: audio.currentTime-start, maxRms});
          }
          audio.pause();
          const stop = audio.currentTime;
          await new Promise(resolve=>setTimeout(resolve,100));
          const held = audio.paused && audio.currentTime === stop;
          await ctx.close();
          const duration = audio.duration;
          URL.revokeObjectURL(playbackUrl);
          return {duration, windows, pauseHeld:held};
        }""")
        assert all(w["advanced"] > 0.3 for w in measured["windows"]), measured
        assert any(w["maxRms"] > 0.001 for w in measured["windows"]), measured
        assert measured["pauseHeld"]
        return dict(file=str(path.relative_to(ROOT)), sha256=hashlib.sha256(data).hexdigest(), **measured)
    finally:
        page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True,
            args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        result = {slot: check(browser, ROOT / name, mime) for slot, (name, mime) in RECORDINGS.items()}
        result["chromium_version"] = browser.version
        browser.close()
    output = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(output, encoding="utf-8")
    else:
        print(output, end="")

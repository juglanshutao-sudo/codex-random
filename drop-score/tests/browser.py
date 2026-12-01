"""Test Drop Score in Chromium. Use --file for a direct file URL, --evidence DIR for WebP and WAV."""

import argparse
import io
import os
import re
import shutil
import tempfile
import wave
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ENTRY = (ROOT / "index.html").as_uri()
RAILS = "#board [data-bar]"


@contextmanager
def standalone_url(direct_file):
    if direct_file:
        yield ENTRY
        return
    document = (ROOT / "index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if self.path != "/index.html":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(document)))
            self.end_headers()
            self.wfile.write(document)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            worker.join()


def load(page, url):
    # The server delivers just the document. All interactions after loading run offline.
    page.context.set_offline(url.startswith("file:"))
    page.goto(url)
    page.context.set_offline(True)


def open_score(browser, errors, width, height, url, mobile=False):
    context = browser.new_context(
        viewport={"width": width, "height": height}, device_scale_factor=1,
        has_touch=mobile, is_mobile=mobile, accept_downloads=True, offline=True,
    )
    # Observe successful Web Audio starts while leaving rendering and the audio graph intact.
    context.add_init_script("""{
        const start = AudioBufferSourceNode.prototype.start;
        window.playedBuffers = [];
        AudioBufferSourceNode.prototype.start = function (...args) {
            const result = start.apply(this, args);
            if (this.buffer) {
                const samples = this.buffer.getChannelData(0);
                let peak = 0;
                for (let i = 0; i < samples.length; i += 101) {
                    peak = Math.max(peak, Math.abs(samples[i]));
                }
                window.playedBuffers.push({length: samples.length, peak});
            }
            return result;
        };
    }""")
    page = context.new_page()
    page.set_default_timeout(5000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    def route(request):
        if request.request.url.startswith(("http://", "https://")) and request.request.url != url:
            errors.append("Unexpected dependency: " + request.request.url)
            request.abort()
        else:
            request.continue_()

    context.route("**/*", route)
    load(page, url)
    expect(page.locator(RAILS).first).to_be_visible()
    page.evaluate("document.fonts.ready")
    dimensions = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    assert dimensions == [width, width], f"Horizontal overflow at {width}: {dimensions}"
    return page


def capture(page, directory, filename):
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / filename
        with Image.open(io.BytesIO(page.screenshot(animations="disabled"))) as image:
            image.convert("RGB").save(destination, format="WEBP", lossless=True, method=4)
        with Image.open(destination) as saved:
            assert saved.size == tuple(page.viewport_size[k] for k in ("width", "height"))
            saved.verify()


def contacts(page):
    return int(re.search(r"\d+", page.locator("#hitCount").inner_text())[0])


def hit_sequence(page):
    return page.locator("#roll [data-hit]").evaluate_all("marks => marks.map(mark => mark.dataset.hit)")


def export_audio(page):
    with page.expect_download() as event:
        page.locator("#download").click()
    download = event.value
    assert download.suggested_filename.endswith(".wav")
    data = Path(download.path()).read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    with wave.open(io.BytesIO(data)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 44100)
        nframes = wav.getnframes()
        assert 0 < nframes <= 10 * wav.getframerate(), nframes
        duration = nframes / wav.getframerate()
        expect(page.locator("#runTime")).to_have_text(f"{duration:.2f} s")
        pcm = wav.readframes(nframes)
        assert len(pcm) == nframes * 2
        assert any(pcm), "export contains only silence"
    return data


def play_through(page):
    release = page.locator("#release")
    release.click()
    expect(release).to_have_attribute("aria-pressed", "true")
    expect(release).to_have_attribute("aria-pressed", "false", timeout=12_000)


def middle(rail):
    rail.scroll_into_view_if_needed()
    box = rail.bounding_box()
    assert box, "missing rail"
    return (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def mouse_drag(page, rail):
    x, y = middle(rail)
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 45, y + 30, steps=6)
    page.mouse.up()


def touch_drag(page, rail):
    x, y = middle(rail)
    session = page.context.new_cdp_session(page)
    try:
        for i in range(7):
            session.send("Input.dispatchTouchEvent", {
                "type": "touchStart" if i == 0 else "touchMove",
                "touchPoints": [{"x": x + 4 * i, "y": y + 2 * i}],
            })
        session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    finally:
        session.detach()


def desktop(page, evidence):
    baseline = export_audio(page)
    if evidence:
        (evidence / "cascade.wav").write_bytes(baseline)
    baseline_count = contacts(page)
    expected_hits = ["r1", "r2", "r3", "r3", "r4", "r5"]
    assert baseline_count == len(expected_hits) and hit_sequence(page) == expected_hits
    play_through(page)
    roll = page.locator("#roll")
    view_box = roll.get_attribute("viewBox")
    viewport = page.viewport_size
    page.set_viewport_size({**viewport, "width": viewport["width"] - 12})
    expect(roll).not_to_have_attribute("viewBox", view_box)
    expect(page.locator("#hitCount")).to_have_text(f"已响 {baseline_count} 击")
    expect(page.locator("#runState")).to_have_text("播放完毕")
    page.set_viewport_size(viewport)
    expect(roll).to_have_attribute("viewBox", view_box)
    expect(page.locator("#hitCount")).to_have_text(f"已响 {baseline_count} 击")
    play_through(page)
    played = page.evaluate("window.playedBuffers")
    assert len(played) >= 2 and all(buf["peak"] > 0 for buf in played), played
    assert hit_sequence(page) == expected_hits
    assert export_audio(page) == baseline, "two releases altered the exported score"
    release = page.locator("#release")
    release.click()
    expect(release).to_have_attribute("aria-pressed", "true")
    release.click()
    expect(release).to_have_attribute("aria-pressed", "false")

    help_button = page.locator("#help")
    help_button.focus()
    help_button.press("Enter")
    expect(page.locator("#guide")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#guide")).to_be_hidden()
    expect(help_button).to_be_focused()

    first = page.locator(RAILS).first
    mouse_drag(page, first)
    assert export_audio(page) != baseline, "dragging the first rail left the WAV unchanged"
    page.locator("#undo").click()
    assert export_audio(page) == baseline, "undo did not restore the original geometry and sound"
    first.focus()
    first.press("ArrowRight")
    expect(first).to_be_focused()
    first.press("Space")
    expect(release).to_have_attribute("aria-pressed", "true")
    first.press("Space")
    expect(release).to_have_attribute("aria-pressed", "false")
    expect(page.locator("#undo")).to_be_enabled()
    page.locator("#undo").click()

    angle = page.locator("#angle")
    initial_angle = int(angle.input_value())
    for _ in range(12):
        angle.press("ArrowRight")
    expect(angle).to_have_value(str(initial_angle + 12))
    edited = export_audio(page)
    assert edited != baseline, "tilting the opening rail did not change the WAV"
    assert hit_sequence(page)[1:] != expected_hits[1:], "tilt should change later impacts"
    load(page, page.url)
    expect(angle).to_have_value(str(initial_angle + 12))
    assert export_audio(page) == edited, "reopening lost the edited score"

    layout = page.locator("#layout")
    layout.select_option("skipping")
    skipping = export_audio(page)
    last_hit = float(page.locator("#roll [data-hit]").last.get_attribute("data-t"))
    with wave.open(io.BytesIO(skipping)) as wav:
        release_tail = wav.getnframes() / wav.getframerate() - last_hit
        assert abs(release_tail - 1.8) < 0.0001, "keep the final note's full decay"
    layout.select_option("echo")
    echo = export_audio(page)
    assert len({baseline, skipping, echo}) == 3, "presets all need distinct audio"
    layout.select_option("cascade")
    assert export_audio(page) == edited
    page.locator("#reset").click()
    expect(angle).to_have_value(str(initial_angle))
    assert export_audio(page) == baseline

    pitch = page.locator("#pitch")
    initial_pitch = pitch.input_value()
    options = pitch.locator("option").evaluate_all("items => items.map(item => item.value)")
    pitch.select_option(next(value for value in options if value != initial_pitch))
    assert export_audio(page) != baseline
    page.locator("#undo").click()
    expect(pitch).to_have_value(initial_pitch)
    source = page.locator("#source")
    initial_source = source.input_value()
    source.press("End")
    expect(source).not_to_have_value(initial_source)
    assert contacts(page) == 0, "rightmost source should miss all rails"
    expect(page.locator("#empty")).to_be_visible()
    expect(page.locator("#download")).to_be_disabled()
    assert hit_sequence(page) == []
    play_through(page)
    page.locator("#undo").click()
    expect(source).to_have_value(initial_source)
    help_button.click()
    reduced = page.locator("#reduced")
    was_reduced = reduced.is_checked()
    reduced.set_checked(not was_reduced)
    assert reduced.is_checked() != was_reduced
    page.keyboard.press("Escape")
    for selector, attribute in (("#trail", "aria-checked"), ("#mute", "aria-pressed")):
        control = page.locator(selector)
        old = control.get_attribute(attribute)
        control.click()
        expect(control).to_have_attribute(attribute, "false" if old == "true" else "true")
        control.click()
        expect(control).to_have_attribute(attribute, old)
    page.evaluate("localStorage.setItem('drop-score.draft.cascade', '{')")
    load(page, page.url)
    expect(angle).to_have_value(str(initial_angle))
    assert export_audio(page) == baseline, "a corrupted draft should open the working preset"
    print(f"Desktop passed: {baseline_count} opening impacts, {len(baseline)}-byte WAV, three distinct layouts.")


def board_position(rail):
    return rail.evaluate("""el => {
        const box = el.getBoundingClientRect();
        const svg = el.ownerSVGElement.getBoundingClientRect();
        return [box.x + box.width / 2 - svg.x, box.y + box.height / 2 - svg.y];
    }""")


def mobile(page):
    first = page.locator(RAILS).first
    original = board_position(first)
    touch_drag(page, first)
    moved = board_position(first)
    assert max(abs(a - b) for a, b in zip(original, moved)) > 8, (original, moved)
    page.locator("#undo").tap()
    restored = board_position(first)
    assert all(abs(a - b) < 1 for a, b in zip(original, restored)), (original, restored)
    release = page.locator("#release")
    release.tap()
    expect(release).to_have_attribute("aria-pressed", "true")
    release.tap()
    expect(release).to_have_attribute("aria-pressed", "false")
    print("Mobile passed: touch drag, undo, tap playback and stop.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, help="Save both opening viewport screenshots and the opening score WAV.")
    parser.add_argument("--file", action="store_true", help="Open the index directly if local Chromium policy permits file URLs.")
    parser.add_argument("--chromium", default=os.getenv("CHROMIUM") or shutil.which("chromium"))
    args = parser.parse_args()
    errors = []
    with tempfile.TemporaryDirectory() as config, standalone_url(args.file) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=args.chromium,
            env={**os.environ, "XDG_CONFIG_HOME": config, "XDG_CACHE_HOME": config},
        )
        print(f"Chromium {browser.version}, standalone page at {url}")
        page = open_score(browser, errors, 1440, 960, url)
        capture(page, args.evidence, "desktop.webp")
        desktop(page, args.evidence)
        page.context.close()
        page = open_score(browser, errors, 390, 844, url, mobile=True)
        capture(page, args.evidence, "mobile.webp")
        mobile(page)
        page.context.close()
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    main()

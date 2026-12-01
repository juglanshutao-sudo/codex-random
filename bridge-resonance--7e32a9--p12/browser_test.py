"""Playwright + system Chromium acceptance checks against the offline instrument."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import tempfile
import wave
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def run(browser, width, height, screenshot):
    page = browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.locator("#scope").wait_for()
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert page.locator(".event").count() == 5
    page.screenshot(path=ROOT / "evidence" / screenshot, full_page=True)
    with page.expect_download() as before:
        page.locator("#wav").click()
    phrase_before = before.value.path().read_bytes()
    page.locator("#pluck-a").click()
    page.wait_for_function("context?.state==='running' && source")
    peak = page.evaluate("(async()=>{const bins=new Float32Array(analyser.fftSize);let peak=0;for(let i=0;i<12;i++){await new Promise(r=>setTimeout(r,12));analyser.getFloatTimeDomainData(bins);for(const x of bins)peak=Math.max(peak,Math.abs(x));}return peak;})()")
    assert peak > 0.025, peak
    assert page.locator("#duration").text_content() == "2.40 s"
    assert page.locator("#instrument-title").text_content() == "String A · coupled"
    wet_b = page.evaluate("source.buffer.getChannelData(1).reduce((peak,value)=>Math.max(peak,Math.abs(value)),0)")
    assert wet_b > 0.01
    if width > 500:
        page.screenshot(path=ROOT / "evidence" / "coupled.png", full_page=True)
    page.locator("#dry").click()
    page.wait_for_function("source && document.getElementById('instrument-title').textContent.endsWith('disconnected')")
    assert page.evaluate("source.buffer.getChannelData(1).every(value => value === 0)")
    if width > 500:
        page.screenshot(path=ROOT / "evidence" / "disconnected.png", full_page=True)
    with page.expect_download() as after:
        page.locator("#wav").click()
    assert after.value.path().read_bytes() == phrase_before
    page.locator("#stop").click()
    assert page.locator("#stop").is_disabled()
    assert page.locator("#duration").text_content() == "4.02 s"
    assert page.locator("#instrument-title").text_content() == "Phrase waveforms"
    page.locator("#add").click()
    assert page.locator(".event").count() == 6
    row = page.locator(".event").last
    row.locator("input").first.fill("2")
    row.locator("input").first.press("Tab")
    row.locator("select").select_option("1")
    row.locator("input").last.fill("0.53")
    row.locator("input").last.press("Tab")
    with page.expect_download() as first:
        page.locator("#save").click()
    phrase = first.value.path().read_bytes()
    assert json.loads(phrase)["events"][-1] == {"time": 2, "string": 1, "strength": 0.53}
    with page.expect_download() as second:
        page.locator("#wav").click()
    pcm = second.value.path().read_bytes()
    with wave.open(str(second.value.path())) as track:
        assert (track.getframerate(), track.getnchannels(), track.getsampwidth(), track.getnframes()) == (48000, 2, 2, 211200)
    page.locator(".event").last.locator("button").click()
    with tempfile.TemporaryDirectory() as temp:
        saved = Path(temp) / "phrase.json"
        saved.write_bytes(phrase)
        page.locator("#open").set_input_files(saved)
        page.wait_for_function("document.getElementById('status').textContent.startsWith('Opened')")
        with page.expect_download() as again:
            page.locator("#wav").click()
        assert again.value.path().read_bytes() == pcm
        precise = json.loads(phrase)
        precise.update(pitches=[196.001, 293.6607], coupling=.2201, loss=.99497)
        precise["events"][1].update(time=.3651, strength=.673)
        saved.write_text(json.dumps(precise))
        page.locator("#open").set_input_files(saved)
        page.wait_for_function("document.getElementById('status').textContent.startsWith('Opened')")
        assert page.locator("#pitch-a").input_value() == '196.001'
        assert page.locator("#coupling").input_value() == '0.2201'
        assert page.locator("#coupling-output").text_content() == '0.2201'
        assert page.locator("#loss").input_value() == '0.99497'
        assert page.evaluate("[...document.querySelectorAll('input[type=number]')].every(field=>field.validity.valid)")
        with page.expect_download() as precise_download:
            page.locator("#save").click()
        assert json.loads(precise_download.value.path().read_bytes()) == precise
        saved.write_text('{"not":"a phrase"}')
        page.locator("#open").set_input_files(saved)
        page.wait_for_function("document.getElementById('status').textContent.startsWith('Could not open')")
        assert page.locator(".event").count() == 6
    assert not errors, errors
    print(f"{width}x{height}: audible analyser peak={peak:.4f}; B peak coupled={wet_b:.4f}/disconnected=0, audition scope, saved phrase isolation, stop, edit, precise reopen and WAV passed")
    page.close()


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium",
                                 args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    print("Chromium", browser.version)
    run(browser, 1440, 1000, "desktop.png")
    run(browser, 390, 844, "mobile.png")

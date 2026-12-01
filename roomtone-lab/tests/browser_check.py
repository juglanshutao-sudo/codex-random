"""Run the offline Roomtone browser checks with Python Playwright and local Chromium."""

import argparse
import base64
import os
import shutil
import tempfile
import wave
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


# Observe the buffer submitted to a real AudioContext. Leave native playback intact.
AUDIO_PROBE = """
window.playedBuffers = [];
const nativeStart = AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start = function (...args) {
    const result = nativeStart.apply(this, args);
    const samples = this.buffer.getChannelData(0);
    const pcm = new DataView(new ArrayBuffer(samples.length * 2));
    for (let i = 0; i < samples.length; i++) {
        const value = Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32768)));
        pcm.setInt16(i * 2, value, true);
    }
    let binary = '';
    for (const byte of new Uint8Array(pcm.buffer)) binary += String.fromCharCode(byte);
    window.playedBuffers.push({ state: this.context.state, pcm: btoa(binary) });
    return result;
};
"""


def selected(page, attribute, value):
    button = page.locator(f'[data-{attribute}="{value}"]')
    state = "aria-checked" if button.get_attribute("role") == "radio" else "aria-pressed"
    expect(button).to_have_attribute(state, "true")
    assert page.locator(f'[data-{attribute}][{state}="true"]').count() == 1


def no_overflow(page):
    width, content = page.evaluate(
        "() => [document.documentElement.clientWidth, document.documentElement.scrollWidth]"
    )
    assert content <= width, f"Content width {content}px exceeds the viewport {width}px"


def open_room(context, entry, errors, single_file):
    origin = urlsplit(entry).netloc

    def allow_local(route):
        url = urlsplit(route.request.url)
        if url.scheme in ("http", "https") and (not origin or url.netloc != origin):
            errors.append(f"External network request: {url.geturl()}")
            route.abort()
        elif single_file and url.scheme in ("file", "http", "https") and route.request.url != entry:
            errors.append(f"Single-file edition requested another resource: {route.request.url}")
            route.abort()
        else:
            route.continue_()

    context.route("**/*", allow_local)
    context.set_offline(not origin)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.on("requestfailed", lambda request: errors.append(f"{request.url}: {request.failure}"))
    page.on("websocket", lambda socket: errors.append(f"Unexpected WebSocket: {socket.url}"))
    page.goto(entry)
    # The loopback option loads the page and local assets once, then runs the entire flow offline.
    context.set_offline(True)
    expect(page.locator("#stage canvas").first).to_be_visible()
    expect(page.locator("#path-count")).to_contain_text("85")
    selected(page, "preset", "hall")
    selected(page, "material", "wood")
    selected(page, "kind", "clap")
    page.evaluate("document.fonts.ready.then(() => true)")
    no_overflow(page)
    return page


def screenshot(page, evidence, name):
    if evidence:
        page.screenshot(path=evidence / name, full_page=True, animations="disabled")


def center(locator):
    box = locator.bounding_box()
    assert box, "Position handle is missing"
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def move_handle(page, touch=False):
    source = page.locator('#stage button[aria-label^="声源位置"]')
    listener = page.locator('#stage button[aria-label^="听者位置"]')
    start, target = (listener, source) if touch else (source, listener)
    page.locator("#stage").scroll_into_view_if_needed()
    x0, y0 = center(start)
    x1, y1 = center(target)
    # Move toward the other handle so the measured distance must decrease.
    x, y = x0 + 0.37 * (x1 - x0), y0 + 0.37 * (y1 - y0)
    before = float(page.locator("#distance").inner_text())
    if touch:
        session = page.context.new_cdp_session(page)
        for event, points in [
            ("touchStart", [{"x": x0, "y": y0}]),
            ("touchMove", [{"x": x, "y": y}]),
            ("touchEnd", []),
        ]:
            session.send("Input.dispatchTouchEvent", {"type": event, "touchPoints": points})
        session.detach()
    else:
        page.mouse.move(x0, y0)
        page.mouse.down()
        page.mouse.move(x, y, steps=8)
        page.mouse.up()
    page.wait_for_function("before => Number(document.querySelector('#distance').textContent) < before",
                           arg=before)


def edit_coordinates(page):
    distance = page.locator("#distance")
    original = distance.inner_text()
    page.locator("#coords-open").click()
    dialog = page.locator("#coords")
    expect(dialog).to_be_visible()
    role = dialog.locator("#point-role")
    x = dialog.locator("#coord-x")
    y = dialog.locator("#coord-y")
    apply = dialog.locator("#coords-apply")
    role.select_option("source")
    target_x, target_y = x.input_value(), y.input_value()
    role.select_option("listener")
    x.fill("999")
    apply.click()
    expect(dialog).to_be_visible()
    assert x.evaluate("input => input.validity.rangeOverflow")
    expect(distance).to_have_text(original)
    x.fill(target_x)
    y.fill("")
    apply.click()
    expect(dialog).to_be_visible()
    assert y.evaluate("input => input.validity.valueMissing")
    y.fill(target_y)
    apply.click()
    expect(dialog).not_to_be_visible()
    expect(distance).to_have_text("0.00")
    page.locator("#reset").click()
    expect(distance).to_have_text(original)


def check_scene(page):
    stamp = page.locator("#plate-code")
    original = stamp.inner_text()
    for preset in ["studio", "gallery", "hall"]:
        page.locator(f'[data-preset="{preset}"]').click()
        selected(page, "preset", preset)
        assert (stamp.inner_text() == original) == (preset == "hall")

    distance = page.locator("#distance")
    original = distance.inner_text()
    page.locator('#stage button[aria-label^="听者位置"]').press("ArrowRight")
    expect(distance).not_to_have_text(original)
    page.locator("#reset").click()
    expect(distance).to_have_text(original)
    edit_coordinates(page)
    move_handle(page)
    page.locator("#reset").click()
    expect(distance).to_have_text(original)

    stage = page.locator("#stage canvas").first
    with_paths = stage.screenshot()
    page.locator("label:has(#paths)").click()
    expect(page.locator("#paths")).not_to_be_checked()
    assert stage.screenshot() != with_paths, "Hiding the paths left the drawing unchanged"
    page.locator("label:has(#paths)").click()
    expect(page.locator("#paths")).to_be_checked()

    wall = page.locator("#wall")
    wall.select_option("left")
    plot = page.get_by_role("slider")
    expect(plot).to_have_attribute("aria-valuemax", "85")
    expect(page.locator(".rt-record")).to_contain_text("左墙")
    plot.press("Home")
    expect(page.locator(".rt-record")).to_contain_text("直达声")
    page.get_by_role("button", name="下一条声程").click()
    expect(plot).to_have_attribute("aria-valuenow", "2")

    # The inspector and menu must stay in sync even when they revisit a previous wall.
    wall.select_option("back")
    expect(page.locator(".rt-record")).to_contain_text("后墙")
    plot.press("Home")
    plot.press("ArrowRight")
    expect(wall).to_have_value("front")
    expect(page.locator(".rt-record")).to_contain_text("前墙")
    wall.select_option("back")
    expect(page.locator(".rt-record")).to_contain_text("后墙")

    page.locator("#guide").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).not_to_be_visible()


def play(page, button):
    count = page.evaluate("window.playedBuffers.length")
    page.locator(button).click()
    page.wait_for_function("n => window.playedBuffers.length > n", arg=count)
    event = page.evaluate("window.playedBuffers.at(-1)")
    assert event["state"] == "running", f"AudioContext state was {event['state']}"
    pcm = base64.b64decode(event["pcm"])
    assert any(pcm), "AudioContext received silence"
    return pcm


def export_wav(page, destination):
    with page.expect_download() as pending:
        page.locator("#export").click()
    download = pending.value
    assert download.failure() is None and download.suggested_filename.lower().endswith(".wav")
    download.save_as(destination)
    with wave.open(str(destination), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 44100)
        assert wav.getcomptype() == "NONE"
        frames = wav.getnframes()
        pcm = wav.readframes(frames)
        assert len(pcm) == 2 * frames and any(pcm)
    return pcm


def check_sound(page, scratch, evidence):
    wet = play(page, "#play")
    dry = play(page, "#dry")
    assert len(wet) > len(dry) and wet[:len(dry)] != dry, "Wet and dry playback lack distinct reflections"
    default_wav = (evidence or scratch) / "hall-wood-clap.wav"
    assert export_wav(page, default_wav) == wet, "WAV data differs from the auditioned room"
    page.locator('[data-material="felt"]').click()
    selected(page, "material", "felt")
    felt = export_wav(page, scratch / "felt.wav")
    assert len(wet) == len(felt) and wet != felt, "Material change did not alter the exported reflections"
    assert felt == play(page, "#play")
    page.locator('[data-material="stone"]').click()
    selected(page, "material", "stone")
    sources = [dry]
    for kind in ["knock", "click"]:
        page.locator(f'[data-kind="{kind}"]').click()
        selected(page, "kind", kind)
        sources.append(play(page, "#dry"))
    assert len(set(sources)) == 3, "Source selection did not change the sound"
    return len(wet) // 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", nargs="?", default=str(Path(__file__).resolve().parents[1]),
                        help="Project directory, local HTML file, or loopback HTTP URL")
    parser.add_argument("--evidence-dir", type=Path, help="Save initial desktop/mobile PNGs and a real WAV")
    parser.add_argument("--single-file", action="store_true", help="Reject additional local asset requests")
    args = parser.parse_args()
    url = urlsplit(args.entry)
    if url.scheme in ("http", "https"):
        if url.hostname not in ("localhost", "::1", "127.0.0.1"):
            parser.error("Only loopback HTTP URLs are supported")
        entry = args.entry
        mode = "loopback load followed by offline interaction"
    else:
        path = Path(args.entry).resolve()
        if path.is_dir():
            path /= "index.html"
        if not path.is_file():
            parser.error(f"Local HTML file does not exist: {path}")
        entry = path.as_uri()
        mode = "offline file navigation"
    if args.evidence_dir:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)

    errors = []
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as playwright:
        executable = os.getenv("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = playwright.chromium.launch(executable_path=executable)
        desktop = browser.new_context(viewport={"width": 1440, "height": 1000})
        desktop.add_init_script(AUDIO_PROBE)
        page = open_room(desktop, entry, errors, args.single_file)
        screenshot(page, args.evidence_dir, "desktop.png")
        check_scene(page)
        frames = check_sound(page, Path(temp), args.evidence_dir)
        desktop.close()

        mobile = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True,
                                     is_mobile=True, device_scale_factor=1)
        page = open_room(mobile, entry, errors, args.single_file)
        screenshot(page, args.evidence_dir, "mobile.png")
        page.locator('[data-preset="gallery"]').tap()
        selected(page, "preset", "gallery")
        move_handle(page, touch=True)
        page.set_viewport_size({"width": 320, "height": 720})
        no_overflow(page)
        mobile.close()
        browser.close()

    assert not errors, "\n".join(errors)
    print(f"Passed desktop and touch flows ({mode}). Export matches {frames} frames of 44.1 kHz mono PCM.")


if __name__ == "__main__":
    main()

"""Build the five-work offline archive or exercise its extracted pages in Chromium."""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import wave
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REV = "7c651ea70ffbbded5de4714ff1230cfdf1478aa9"
WORKS = {
    "cycle-plates--09cc1f--p12": ("流色印版", ["samples/night.cycle.json"]),
    "sprout-atlas--09cc1f--p13": ("芽线棋桌", []),
    "corner-king--09cc1f--p14": ("四角归王", ["evidence/ring-game.json"]),
    "loopward-capture--09cc1f--p15": ("环轨吃子", ["evidence/local-match.json"]),
    "room-palimsest--09cc1f--p16": ("回录之室", ["samples/door-original.wav"]),
}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def build_zip():
    entries = {}
    for folder, (_, fixtures) in WORKS.items():
        names = git("ls-tree", "--name-only", REV + ":" + folder).decode().splitlines()
        static = [n for n in names if Path(n).suffix in {".html", ".js", ".mjs", ".css", ".svg"}]
        if "index.html" not in static:
            raise ValueError("Missing entry point: " + folder)
        for name in static + fixtures:
            path = folder + "/" + name
            entries[path] = git("show", REV + ":" + path)
    entries["SOURCES.sha256"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {path}\n"
        for path, data in sorted(entries.items())
    ).encode()
    links = "".join(
        f'<li><a href="{folder}/">{title}</a></li>\n'
        for folder, (title, _) in WORKS.items()
    )
    entries["index.html"] = (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<link rel="icon" href="data:,"><title>五作离线体验包</title>'
        '<main><h1>五作离线体验包</h1><ul>' + links + '</ul></main></html>\n'
    ).encode()
    # Browsers may request a root fallback favicon when a project does not set one.
    # Use a tiny monochrome ICO for the launcher and default icon requests.
    import struct
    pixels = bytes([0b10000001, 0, 0, 0] + [0, 0, 0, 0] * 6 + [0b10000001, 0, 0, 0])
    bitmap = (struct.pack("<IiiHH6I", 40, 8, 16, 1, 1, 0, 32, 0, 0, 2, 0)
              + bytes((0xf5, 0xf5, 0xf5, 0, 0x34, 0x3c, 0x18, 0)) + pixels + bytes(32))
    entries["favicon.ico"] = struct.pack("<HHHBBBBHHII", 0, 1, 1, 8, 8, 2, 0, 1, 1, len(bitmap), 22) + bitmap
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(entries.items()):
            member = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, data)
    return buffer.getvalue()


def exercise(page, folder, root):
    # Assertions inspect the visible result or the real downloaded bytes.
    if folder.startswith("cycle-"):
        page.locator("#file").set_input_files(root / folder / "samples/night.cycle.json")
        page.locator("#status").filter(has_text="工程已打开").wait_for()
        page.locator("#export").click()
        with page.expect_download() as event:
            page.locator("#confirm").click()
        with zipfile.ZipFile(event.value.path()) as frames:
            timing = json.loads(frames.read("timing.json"))
            assert frames.read("frames.png").startswith(b"\x89PNG\r\n\x1a\n")
        assert timing["completeLoop"] and timing["count"] == len(timing["frames"]) > 1
        return f"夜景工程 → PNG 帧表，完整循环 {timing['count']} 帧"
    if folder.startswith("sprout-"):
        page.locator("#open-library").click()
        page.locator('[data-preset="leaf"]').click()
        page.locator("#tap").click()
        for letter in "AB":
            center = page.locator(f'[data-seed="{letter}"] circle').first.evaluate(
                "c => {const p = new DOMPoint(c.cx.baseVal.value, c.cy.baseVal.value)"
                ".matrixTransform(c.getScreenCTM()); return [p.x, p.y]}"
            )
            page.mouse.click(*center)
        page.locator("#midpoint").click()
        result = page.locator("#turn-title").inner_text()
        assert result == "赤墨获胜", result
        return "一叶终手 A→B，在线上种点并判为赤墨获胜"
    if folder.startswith("corner-"):
        page.locator("#setupbtn").click()
        page.select_option("#start", "ring")
        page.select_option("#opponent", "duo")
        page.locator("#config .primary").click()
        for cell in ("F10", "F8"):
            page.locator(f'[data-cell="{cell}"]').click()
        assert page.locator("#status").inner_text() == "攻方胜利"
        assert page.locator(".ring").count() == 8
        return "F10→F8，攻方胜利，显示八格合围"
    if folder.startswith("loopward-"):
        page.locator('#board [data-cell="8"]').click()
        page.locator("#barTitle").filter(has_text="B5 → C5").wait_for()
        page.locator("#confirm").click()
        assert page.locator("#rc").inner_text() == "2"
        assert page.locator("#cursor").inner_text() == "1 / 1"
        return "B5→C5 单环吃子，朱方余两子，棋谱 1 / 1"
    page.locator("#play:enabled").wait_for(timeout=30000)
    page.locator("#local").set_input_files(root / folder / "samples/door-original.wav")
    page.locator("#source-name").filter(has_text="door-original.wav").wait_for()
    page.locator("#play:enabled").wait_for(timeout=30000)
    page.locator('[data-gen="8"]').click()
    page.locator("#compare").click()
    page.wait_for_function("document.querySelector('#transport-state').textContent === '对听结束'")
    with page.expect_download() as event:
        page.locator("#download").click()
    with wave.open(str(event.value.path()), "rb") as recording:
        assert (recording.getnchannels(), recording.getframerate(), recording.getsampwidth()) == (1, 16000, 2)
        frames = recording.getnframes()
        assert any(recording.readframes(frames))
    return f"导入《门里》，对听第八代并导出节目，{frames} 帧 PCM，含非零样本，16 kHz 单声道"


class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verify(package):
    from playwright.sync_api import sync_playwright

    if build_zip() != package.read_bytes():
        raise ValueError("ZIP bytes differ from the frozen Git source and expected archive layout")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(package) as archive:
            archive.extractall(root)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHTTP, directory=str(root))) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as runtime:
                    browser = runtime.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
                    print("Chromium", browser.version)
                    base = f"http://127.0.0.1:{server.server_port}/"
                    for folder in WORKS:
                        context = browser.new_context()
                        errors, local = [], []
                        def route(request):
                            url = urlsplit(request.request.url)
                            if url.scheme in ("http", "https") and url.netloc != urlsplit(base).netloc:
                                errors.append("external " + request.request.url)
                                request.abort()
                            else:
                                request.continue_()
                        context.route("**/*", route)
                        context.on("response", lambda response: errors.append(f"{response.status} {response.url}")
                                   if response.status >= 400 else local.append(response.url))
                        context.on("requestfailed", lambda request: errors.append(f"{request.failure} {request.url}"))
                        page = context.new_page()
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                        page.goto(base)
                        page.get_by_role("link", name=WORKS[folder][0], exact=True).click()
                        result = exercise(page, folder, root)
                        page.wait_for_load_state("load")
                        if errors:
                            raise RuntimeError(f"{folder}: {errors}")
                        print(f"{folder[-3:].upper()} | {result} | {len(local)} responses | errors 0")
                        context.close()
                    browser.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "verify"])
    parser.add_argument("archive", nargs="?", type=Path, default=HERE / "browser-pack.zip")
    args = parser.parse_args()
    if args.action == "build":
        data = build_zip()
        with tempfile.NamedTemporaryFile(dir=args.archive.parent, delete=False) as target:
            target.write(data)
            staging = Path(target.name)
        staging.replace(args.archive)
    else:
        verify(args.archive)
    print(hashlib.sha256(args.archive.read_bytes()).hexdigest(), args.archive.name)

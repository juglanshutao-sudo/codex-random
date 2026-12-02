"""Optional offline browser exercise. Requires Chromium and Python Playwright."""
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
handler = partial(SimpleHTTPRequestHandler, directory=root / "edition")
with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"),
                                 args=["--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(f"http://127.0.0.1:{server.server_port}/follow.html")
    page.wait_for_function("document.querySelector('audio').readyState >= 1")
    audio = page.locator("audio")
    assert abs(audio.evaluate("a=>a.duration") - 244) < .01
    print("Chromium", browser.version, "localhost, mobile viewport 390 x 844")
    print("media", audio.evaluate('a=>({file:a.dataset.editionFile,duration:a.duration})'))
    for label, onset, movement, phrase in [
        ("II. Turning wheel", 72, "II. Turning wheel", None),
        ("Cobalt’s return", 217, "III. The last vessel", "remembered knocks"),
        ("Final answer", 220, "III. The last vessel", "completed"),
        ("I. An empty place", 0, "I. An empty place", None),
    ]:
        page.get_by_role("button", name=label, exact=True).click()
        page.wait_for_function('!document.querySelector("audio").seeking')
        assert abs(audio.evaluate("a=>a.currentTime") - onset) < .05
        assert page.locator("#movement").inner_text() == movement
        if phrase:
            assert phrase in page.locator("tr.current").inner_text()
            audio.evaluate("a=>a.play()")
            page.wait_for_function('t => document.querySelector("audio").currentTime > t + .1', arg=onset)
            audio.evaluate("a=>a.pause()")
        print(f"Seek {onset:.2f} s via {label}: {movement}")
    audio.evaluate("a=>a.play()")
    page.wait_for_function('document.querySelector("audio").currentTime >= 3.1')
    audio.evaluate("a=>a.pause()")
    row = page.locator("tr.current").inner_text().split()
    assert row[-1] == "unanswered" and "D4" in row and "Moon" in row
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print("Playback advanced from zero through Moon's D4 at 3.00 s. Row:", " ".join(row))
    print("No horizontal overflow or JavaScript errors.")
    browser.close()

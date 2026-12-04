"""Exercise the independent V1 review scenarios, printing observable UI output."""
import shutil
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def check():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width":390,"height":844})
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.locator("#up").click()
        page.keyboard.press("Space")
        page.reload()
        assert page.locator(".track.record .used").all_text_contents() == ["↑", "·"]
        print("Click Up then Space: UW restored after refresh")
        page.locator("#primary").focus()
        page.keyboard.press("Space")
        print("Space on native handoff button:",page.locator("#mode").inner_text())
        for step in range(3):
            page.locator("#wait").click()
        print("Tape tail cell:", repr(page.locator(".track.record .sel").inner_text()))
        page.locator("#import").set_input_files(ROOT/"evidence/final-reel.json")
        page.wait_for_function("document.querySelector('#scene').textContent==='放映成功'")
        page.locator("#replay").click()
        for t in range(1,13):
            page.locator("#forth").click()
            if t in (8,12):
                letter={8:'A',12:'B'}[t]
                glyph=page.locator("#board g").filter(has=page.locator("title",has_text="门 "+letter)).last
                right_arrow=glyph.locator('path[d="M-14 0h27m-5-4 5 4-5 4"]').count()
                state=page.locator("#readout").inner_text()
                print(f"Final reel t={t}, gate {letter}: right arrow={right_arrow}, {state}")
        browser.close()


if __name__=="__main__":
    check()

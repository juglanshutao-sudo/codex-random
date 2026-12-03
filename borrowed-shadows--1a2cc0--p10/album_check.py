"""Exercise one album with simultaneous saves, deletes and a legacy V1 collection."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def main():
    root = Path(__file__).resolve().parent
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        context = browser.new_context()
        url = f"http://127.0.0.1:{server.server_port}/"
        context.add_init_script("""if (!localStorage.getItem("borrowed-shadows.album.v1")) {
            localStorage.setItem("borrowed-shadows.album.v1", JSON.stringify([{
              id:"legacy", act:0, rig:{lamps:[-48,0,46],shifts:[[0,0],[0,0],[0,0]]}
            }]));
        }""")
        a,b = context.new_page(),context.new_page()
        for page in (a,b):
            page.goto(url)
            expect(page.locator("#count")).to_have_text("1")
        a.locator("#acts button").nth(1).click()
        b.locator("#acts button").nth(2).click()
        for pg in (a,b):
            pg.locator("#capture").click()
        # A click queues an asynchronous transaction. Reload the origin after both saves acknowledge commit.
        for pg in (a,b):
            expect(pg.locator("#notice")).to_contain_text("已留住")
        a.reload()
        expect(a.locator("#count")).to_have_text("3")
        for pg in (a,b):
            pg.locator("#album").click()
            expect(pg.locator(".shot")).to_have_count(3)
        row = a.locator(".shot").filter(has_text="第一幕")
        row.get_by_role("button",name="移除").click()
        expect(b.locator(".shot")).to_have_count(2)
        for i,pg in enumerate((a,b),start=1):
            pg.keyboard.press("Escape")
            pg.locator("#acts button").nth(i).click()
        # Queued normal click handlers from both documents contend for ten free places.
        for pg in (a,b):
            pg.evaluate("()=>{ for(let i=0;i<12;i++) document.querySelector('#capture').click() }")
        for pg in (a,b):
            expect(pg.locator("#count")).to_have_text("12")
            pg.reload()
            pg.locator("#album").click()
            expect(pg.locator(".shot")).to_have_count(12)
            assert not pg.locator(".shot").filter(has_text="第一幕").count()
        browser.close()
        server.shutdown()
    print("PASS: V1 imported once, 2 stale tabs saved distinct scenes, live delete, 24 contending clicks preserved the 12-shot cap on reload.")


if __name__ == "__main__":
    main()

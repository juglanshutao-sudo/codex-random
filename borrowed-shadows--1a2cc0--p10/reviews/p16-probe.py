"""Black-box browser review: export pixel equality and a two-tab album interleaving."""
import base64
import io
import json
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from PIL import Image
from playwright.sync_api import sync_playwright

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent


def canvas_image(pg):
    pg.evaluate('new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(f)))')
    return Image.open(io.BytesIO(base64.b64decode(pg.locator("#screen").evaluate("c=>c.toDataURL().split(',')[1]")))).convert("RGB")


def probe():
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which("chromium"))
        context=browser.new_context(accept_downloads=True,viewport={"width":1024,"height":780})
        a,b=context.new_page(),context.new_page()
        for page in (a,b): page.goto(f"http://127.0.0.1:{server.server_port}/")
        a.locator("#acts button").nth(1).click()
        a.locator("#lamp2").focus()
        a.keyboard.press("End")
        a.locator("[data-mode=paper]").click()
        a.locator("#layerChoices button").nth(1).click()
        a.locator("#screen").focus()
        a.keyboard.press("Shift+ArrowUp")
        a.keyboard.press("Shift+ArrowRight")
        a.locator("[data-mode=probe]").click()
        a.locator("#screen").click(position={"x":123,"y":94})
        preview=canvas_image(a)
        xy=[int(a.locator("#probe"+str(i)).input_value()) for i in range(2)]
        pixel=preview.getpixel(tuple(xy))
        reported=a.locator("#probeResult").inner_text()
        assert " / ".join(map(str,pixel)) in reported
        a.locator("#capture").click()
        a.locator("#album").click()
        with a.expect_download() as dl:
            a.get_by_role("button",name="下载 PNG",exact=True).click()
        path=OUT/"p16-act2.png"
        dl.value.save_as(path)
        png=Image.open(path).convert("RGB")
        assert png.crop((0,0,*preview.size)).tobytes()==preview.tobytes() and png.height>preview.height
        a.keyboard.press("Escape")
        a.reload()
        a.locator("#album").click()
        a.get_by_role("button",name="回到此幕").click()
        assert canvas_image(a).tobytes()==preview.tobytes()
        # Open B before A's first save. B is still showing the initial first act.
        b.locator("#acts button").nth(2).click()
        b.locator("#capture").click()
        a.reload()
        a.locator("#album").click()
        persisted=a.locator("article.shot strong").all_text_contents()
        report=dict(browser=browser.version, sampled_xy=xy, rgb=pixel, probe=reported,
                    downloaded_size=png.size, matched_pixels=preview.width*preview.height,
                    restored_pixels_match=True, after_two_tabs_saved=persisted)
        browser.close()
        server.shutdown()
        return report


if __name__=="__main__":
    print(json.dumps(probe(),ensure_ascii=False,indent=2))

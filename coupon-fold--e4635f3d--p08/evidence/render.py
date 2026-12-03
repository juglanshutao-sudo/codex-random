"""Optional visual check of the static report, using local Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

here=Path(__file__).resolve().parent
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(here/'offset'))) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    for name,viewport in [("desktop",{"width":1120,"height":870}),("narrow",{"width":390,"height":820})]:
        page=b.new_page(viewport=viewport)
        page.goto(f"http://127.0.0.1:{server.server_port}/sheet.html")
        assert page.locator("img").evaluate_all("(imgs) => imgs.every(x => x.complete && x.naturalWidth > 0)")
        assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
        assert page.get_by_text("折线定位",exact=True).is_visible()
        page.screenshot(path=here/(name+".png"))
        if name=="desktop":
            page.emulate_media(media="print")
            page.add_style_tag(content="html{filter:grayscale(1)}")
            page.locator(".figs").screenshot(path=here/"print-gray.png")
            page.emulate_media(media="screen")
        if name=="narrow":
            page.locator(".scroll").first.evaluate("(e) => e.scrollLeft = e.scrollWidth")
            assert page.locator(".scroll").first.evaluate("(e) => e.scrollLeft > 0")
        page.get_by_role("link",name="打开 1∶1 毫米 SVG").click()
        assert page.locator("svg #BEND_DOWN line").count()==1
        text=page.locator("svg #INSPECTION_NOTES text").all_text_contents()
        assert text==["B1 ↑ 33.885 mm","B2 ↓ 56.300 mm"]
        print(name,viewport,"embedded assets, viewport width, marks and scale checked")
        page.close()
    b.close()
    server.shutdown()

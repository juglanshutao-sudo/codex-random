"""Exercise the shipped player on real HTTP 200-only and HTTP 206-capable static servers."""
import asyncio
from contextlib import contextmanager
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen

from aiohttp import web
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/"evidence"
TRACKS = ["drift", "mooring", "weft", "comma-tide"]
TIMES = [11.28, 20.80, 31.76, 36.06]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def simple_server():
    handler = partial(QuietHandler,directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()


@contextmanager
def range_server():
    loop = asyncio.new_event_loop()
    app = web.Application()
    app.router.add_static("/",ROOT)
    runner = web.AppRunner(app)
    async def start():
        await runner.setup()
        site = web.TCPSite(runner,"127.0.0.1",0)
        await site.start()
        return runner.addresses[0][1]
    port = loop.run_until_complete(start())
    worker = Thread(target=loop.run_forever,daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        asyncio.run_coroutine_threadsafe(runner.cleanup(),loop).result(5)
        loop.call_soon_threadsafe(loop.stop)
        worker.join()
        loop.close()


def settled(page, resume):
    page.wait_for_function("r=>!pending && current.paused!==r && !get('error').textContent",arg=resume,timeout=7000)


def run(browser, url, mode, status):
    request = Request(url+"/audio/comma-tide.flac",headers={"Range":"bytes=128-255"})
    with urlopen(request) as response:
        assert response.status==status
        print(mode,"Range bytes=128-255 ->",response.status,response.headers.get("Content-Range","full file"))
    mobile = status==200
    width = 390 if mobile else 1280
    page = browser.new_page(viewport={"width":width,"height":844 if mobile else 900},has_touch=mobile,reduced_motion="reduce")
    errors = []
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(url+"/index.html",wait_until="domcontentloaded")
    def act(control):
        if mobile:
            control.tap()
        else:
            control.focus()
            control.press("Enter")
    for i,t in enumerate(TIMES):
        act(page.locator("#jumps button").nth(i))
        settled(page,True)
        page.wait_for_function("t=>current.currentTime>t+.12",arg=t,timeout=2500)
        observed = page.evaluate("""()=>({t:current.currentTime, heading:get('cue').textContent, offset:get('offset').textContent, range:current.seekable.end(0)})""")
        assert t+.1 < observed["t"] < t+.85 and observed["range"]>=43.95
        assert ["引潮","折帆","满汐","解缆"][i] in observed["heading"]
        print(f"  cue {t:.2f}s -> {observed['t']:.3f}s {observed['heading']} {observed['offset']} range 0–{observed['range']}")
    act(page.locator("#jumps button").nth(1))
    settled(page,True)
    for name in TRACKS:
        before = page.evaluate("current.currentTime")
        act(page.locator(f'[data-track="{name}"]'))
        settled(page,True)
        after = page.evaluate("current.currentTime")
        assert -0.02 <= after-before < .8
        actual_hash = page.evaluate("""async()=>{const bytes=await (await fetch(current.currentSrc)).arrayBuffer();
          const hash=await crypto.subtle.digest('SHA-256',bytes);
          return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
        }""")
        assert actual_hash==hashlib.sha256((ROOT/"audio"/(name+".flac")).read_bytes()).hexdigest()
        assert page.evaluate("selected.name")==name
        assert page.locator(f'[data-track="{name}"]').get_attribute("aria-pressed")=="true"
        print(f"  playing -> {name:<11}  delta={after-before:+.3f}s  FLAC SHA-256={actual_hash[:12]}…")
    act(page.locator("#play"))
    settled(page,False)
    before = page.evaluate("current.currentTime")
    act(page.locator('[data-track="mooring"]'))
    settled(page,False)
    assert abs(page.evaluate("current.currentTime")-before)<.01
    # Screenshot a real completed interaction, not the unplayed initial state.
    if not mobile:
        act(page.locator("#jumps button").nth(2))
        settled(page,True)
        act(page.locator('[data-track="drift"]'))
        settled(page,True)
        act(page.locator("#play"))
        settled(page,False)
    assert page.evaluate("document.documentElement.scrollWidth")==width
    assert all(box["height"]>=44 for box in page.locator("button, footer a").evaluate_all("xs=>xs.map(x=>({height:x.getBoundingClientRect().height}))"))
    page.screenshot(path=str(EVIDENCE/("player-mobile.png" if mobile else "player-desktop.png")),full_page=True)
    print("  screenshot",width,"px",page.evaluate("({track:selected.name,at:current.currentTime,cue:get('cue').textContent})"))
    slider=page.get_by_role("slider")
    if mobile:
        box=slider.bounding_box()
        page.touchscreen.tap(box["x"]+box["width"]*.55,box["y"]+box["height"]/2)
        settled(page,False)
        assert 21<page.evaluate("current.currentTime")<27
        print("  touch scrub, paused at",round(page.evaluate("current.currentTime"),3),"s")
    slider.focus(); slider.press("Home"); settled(page,False)
    assert page.evaluate("current.currentTime")==0
    slider.press("ArrowRight"); settled(page,False)
    assert .005 < page.evaluate("current.currentTime") < .025
    slider.press("End"); settled(page,False)
    assert page.locator("#play").text_content()=="重播"
    act(page.locator("#play"));settled(page,True)
    page.wait_for_function("current.currentTime>.15&&current.currentTime<1.5")
    # Several inputs in the same tick must leave the latest command in control.
    page.evaluate("""()=>{get('jumps').children[0].querySelector('button').click();
                            get('jumps').children[2].querySelector('button').click();
                            document.querySelector('[data-track="weft"]').click();}""")
    settled(page,True)
    assert page.evaluate("selected.name==='weft' && current.currentTime>=31.76 && current.currentTime<33")
    print("  keyboard Home / Right / End / replay; rapid cue and track changes; no overflow; uncaught errors",errors)
    assert not errors
    page.close()


def broken_source(browser,url):
    page=browser.new_page()
    page.route("**/audio/drift.flac",lambda route: route.fulfill(status=404,body="missing"))
    page.goto(url+"/index.html",wait_until="domcontentloaded")
    page.locator('[data-track="drift"]').click()
    page.wait_for_function("get('error').textContent.includes('404')")
    assert page.evaluate("current.paused")
    page.unroute("**/audio/drift.flac")
    page.locator("#jumps button").nth(1).click();settled(page,True)
    assert page.evaluate("selected.name==='drift' && current.currentTime>=20.8")
    print("  HTTP 404 error shown; same track retried and reached second landing")
    page.close()


if __name__=="__main__":
    with simple_server() as simple, range_server() as ranges, sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
        print("Chromium",browser.version,flush=True)
        run(browser,simple,"standard library",200)
        broken_source(browser,simple)
        run(browser,ranges,"aiohttp",206)
        browser.close()

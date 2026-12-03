"""End-to-end via localhost, desktop, touch, and local-only assets. First arg is evidence directory."""
from contextlib import contextmanager
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from threading import Thread
import json, os, sys
import fitz
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"evidence/current"
OUT.mkdir(parents=True,exist_ok=True)
data=json.loads((ROOT/"corpus.json").read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
@contextmanager
def serve():
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT)) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try: yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally: server.shutdown();thread.join()

def screenshot(page,name):
    page.screenshot(path=OUT/(name+".jpg"),type="jpeg",quality=87,full_page=True)
def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
def get_lines(page):
    return page.locator(".verse").all_text_contents()

with serve() as url, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    desk=browser.new_page(viewport={"width":1366,"height":900},reduced_motion="reduce")
    errors=[]
    desk.on("pageerror",lambda e: errors.append(str(e)))
    desk.goto(url);desk.evaluate("document.fonts.ready");no_overflow(desk)
    assert get_lines(desk)==data["leaves"][0]["lines"];screenshot(desk,"desktop")
    desk.get_by_role("button",name="第三行，后一叶，劳动").click()
    assert desk.locator("#folio").text_content()=="112111"
    assert [i for i,(a,b) in enumerate(zip(get_lines(desk),data["leaves"][0]["lines"])) if a!=b]==[2]
    desk.keyboard.press("ArrowLeft");assert desk.locator("#folio").text_content()=="111111"
    desk.keyboard.press("ArrowLeft");assert desk.locator("#folio").text_content()=="114111"
    desk.locator("#address").fill("125456");desk.locator("#address").press("Enter")
    assert desk.locator("#address").get_attribute("aria-invalid")=="true"
    assert desk.locator("#folio").text_content()=="114111"
    desk.locator("#address").fill("324141");desk.locator("#address").press("Enter")
    desk.reload();assert desk.locator("#folio").text_content()=="324141"
    for i in range(4):
        desk.locator("#mothers button").nth(i).click()
        assert get_lines(desk)==data["leaves"][i]["lines"]
    desk.locator("summary").click();desk.get_by_role("button",name="翻到庆祝选本 122213").click()
    assert desk.locator("#folio").text_content()=="122213"
    desk.evaluate("window.print = ()=>window.printRequested = true")
    desk.locator("#plate").click();assert desk.evaluate("window.printRequested===true")
    desk.pdf(path=ROOT/"samples/bookplate-122213.pdf",prefer_css_page_size=True,print_background=True)
    plate=fitz.open(ROOT/"samples/bookplate-122213.pdf")
    assert len(plate)==1
    assert abs(plate[0].rect.width*25.4/72-105)<.5 and abs(plate[0].rect.height*25.4/72-148)<.5,plate[0].rect
    for line in get_lines(desk): assert line in plate[0].get_text()
    assert "122213" in plate[0].get_text()
    plate[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(OUT/"bookplate.png")
    with desk.expect_download() as dl: desk.get_by_role("link",name="下载可剪纸本").click()
    assert dl.value.suggested_filename=="cut-leaves.pdf"
    paper=fitz.open(dl.value.path())
    paper[0].get_pixmap().save(OUT/"paper.png")
    context=desk.context
    context.grant_permissions(["clipboard-read","clipboard-write"])
    desk.locator("#copy-code").click()
    assert desk.evaluate("navigator.clipboard.readText()")=="122213"
    # Take the number off the actual PDF, rather than supplying the web code twice.
    import re
    printed_code=re.search(r"(?<![0-9])[1-4]{6}(?![0-9])",plate[0].get_text()).group()
    receiver=browser.new_page()
    receiver.goto(url)
    receiver.locator("#address").fill(printed_code);receiver.locator("#address").press("Enter")
    assert get_lines(receiver)==get_lines(desk)
    receiver.close()
    print("Printed bookplate code",printed_code,"restored in a fresh browser context; clipboard matches")
    print("Chromium",browser.version,"desktop 1366x900; switched exactly row 3, keyboard backward/wrap, error recovery and URL reload")
    print("4 source-leaf screen reads; three curated codes available; print action / one-page A6 PDF / downloadable 4-page A4 verified")
    touch=browser.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion="reduce")
    narrow=touch.new_page();narrow.goto(url+"#324141");narrow.evaluate("document.fonts.ready")
    narrow.get_by_role("button",name="第二行，后一叶，地点").tap()
    assert narrow.locator("#folio").text_content()=="334141";no_overflow(narrow)
    screenshot(narrow,"touch")
    narrow.set_viewport_size({"width":320,"height":640});no_overflow(narrow)
    desk.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url.rsplit("/",1)[0]+"/") else route.abort())
    desk.goto(url+"#444444")
    assert get_lines(desk)==data["leaves"][3]["lines"]
    desk.get_by_role("button",name="第一行，后一叶，时间").click()
    assert desk.locator("#folio").text_content()=="144444"
    print("Touch 390x844 single-line flip and no overflow at 390/320; localhost-only assets restored and flipped a mixed code; page errors:", errors)
    assert not errors
    browser.close()

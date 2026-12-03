"""Reproduce the reviewer's step with the viewport scrolled to the control."""
import argparse
import functools
import json
import shutil
import threading
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright
from verify import ROOT, EVIDENCE, QuietHandler


def measure(page):
    return page.evaluate("""() => {
      const svg=document.querySelector('#disc');
      const m=svg.getScreenCTM();
      const disk={top:m.f-60*m.d,bottom:m.f+60*m.d,left:m.e-60*m.a,right:m.e+60*m.a};
      const point=document.querySelector('#disc circle:last-child').getBoundingClientRect();
      const next=document.querySelector('#next').getBoundingClientRect();
      const visible=r=>r.top>=0 && r.bottom<=innerHeight &&
        r.left>=0 && r.right<=innerWidth;
      return {phase:document.querySelector('#phase').textContent,
        wholeDisc:visible(disk),marker:visible(point),next:visible(next),
        diskTop:Math.round(disk.top),diskBottom:Math.round(disk.bottom),
        nextTop:Math.round(next.top),scrollY:Math.round(scrollY)};
    }""")


def main(stage,base):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which("chromium"), args=[
            "--no-sandbox","--disable-crashpad-for-testing","--no-zygote",
            "--single-process","--disable-gpu","--disable-dev-shm-usage"])
        page=b.new_page(viewport={"width":390,"height":844},has_touch=True)
        for width,height in [(390,844),(320,568)]:
            page.set_viewport_size({"width":width,"height":height})
            page.goto(base+"/index.html#e=1&r=5&p=11&d=-1")
            page.evaluate("document.fonts.ready")
            page.locator("#next").evaluate("e=>e.scrollIntoView({block:'center'})")
            before=measure(page)
            page.locator("#next").tap()
            after=measure(page)
            assert "55° · 白" in before["phase"] and "60° · 黑" in after["phase"]
            if stage!="before":
                assert after["wholeDisc"] and after["marker"] and after["next"]
                assert before["scrollY"]==after["scrollY"]
            print(width,height,json.dumps({"beforeTap":before,"afterTap":after},ensure_ascii=False))
            if width==390:
                page.screenshot(path=str(EVIDENCE/("v2-phone-"+stage+".png")))
        b.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["before","after"])
    args=parser.parse_args()
    handler=functools.partial(QuietHandler,directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            main(args.stage,"http://127.0.0.1:"+str(server.server_port))
        finally:
            server.shutdown()

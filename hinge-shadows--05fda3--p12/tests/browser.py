"""Drive this project on localhost and store the real browser frames and checks."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import json
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs"/"evidence"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

@contextmanager
def server():
    with ThreadingHTTPServer(("127.0.0.1",3412),partial(QuietHandler,directory=str(ROOT))) as s:
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        try: yield "http://127.0.0.1:3412/"
        finally: s.shutdown();t.join()

def degree(d): return ("+" if d>0 else "")+str(d)+"°"
def fold(page,i,d):
    page.locator("#joints button").nth(i-1).click()
    page.locator("#angles").get_by_role("button",name=degree(d),exact=True).click()
def score(page): return page.locator("#screens .screen-foot span").all_text_contents()
def shot(page,name):
    page.evaluate("scrollTo(0,0)")
    page.screenshot(path=OUT/(name+".png"),animations="disabled",full_page=name=="curtain-call")
def verify():
    with server() as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        log={"browser":browser.version,"views":{}}
        errors=[]
        for name,v in [("desktop",{"width":1360,"height":860}),("mobile",{"width":390,"height":844})]:
            ctx=browser.new_context(viewport=v,is_mobile=name=="mobile",has_touch=name=="mobile",reduced_motion="reduce")
            p=ctx.new_page();p.on("pageerror",lambda ex:errors.append(str(ex)))
            p.goto(url);p.locator("#angles button").last.wait_for();p.evaluate("document.fonts.ready")
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            shot(p,name)
            p.locator(".magnify").first.click()
            assert p.locator("#zoomDialog").evaluate("d=>d.open")
            assert p.locator("#zoomTitle").inner_text()=="栈桥亮起塔灯"
            p.keyboard.press("Escape")
            p.locator("#guide").click()
            assert p.locator("#guideDialog").evaluate("d=>d.open")
            initial_cal=p.locator("#calPlots").inner_text()
            p.locator("#lampD").select_option("800")
            assert p.locator("#calPlots").inner_text()!=initial_cal
            p.locator("#wallS").select_option("300")
            if name=="mobile":shot(p,"near-lamp-mobile")
            with TemporaryDirectory() as dest:
                with p.expect_download() as trace:p.locator("#trace").click()
                trace_path=Path(dest)/"trace.svg";trace.value.save_as(trace_path)
                content=trace_path.read_text()
                assert "灯距 800 mm" in content and "幕距 300 mm" in content
                root=ElementTree.fromstring(content)
                assert root.attrib["width"].endswith("mm") and root.attrib["height"].endswith("mm")
                if name=="desktop":(OUT/"harbor-D800-S300.svg").write_text(content+"\n")
                assert "40 mm 校准线" in content and 'mm" height="' in content
                with p.expect_download() as f: p.locator("#paperlink").click()
                path=Path(dest)/"paper.svg";f.value.save_as(path)
                assert 'width="297mm"' in path.read_text()
            p.keyboard.press("Escape")
            assert not p.locator("#guideDialog").evaluate("d=>d.open")
            fold(p,1,90);first=score(p)
            p.locator("#undo").click()
            assert p.locator("#moves").inner_text()=="0 次折动"
            p.locator("#hint").click();assert "可调到" in p.locator("#hintline").inner_text()
            fold(p,1,-90);fold(p,2,90)
            assert score(p)[0]=="吻合 100%" and score(p)[1]!="吻合 100%"
            assert p.locator("#finish").is_hidden()
            p.reload();p.locator("#angles button").last.wait_for();assert score(p)[0]=="吻合 100%"
            p.locator("#restart").click()
            for i,target in enumerate([[90,-90],[0,90,-90],[90,-90,90,-90]]):
                for j,d in enumerate(target,1): fold(p,j,d)
                assert score(p)==["吻合 100%"]*2 and p.locator("#finish").is_visible()
                if name=="desktop" and i==2: shot(p,"curtain-call")
                p.locator("#finish button").click()
            assert p.locator("#acttitle").inner_text()=="港口点灯" and p.locator("#finish").is_hidden()
            # Reach the known legal starting pose of a blocked continuous turn.
            p.locator("#acts button").nth(2).click()
            p.locator("#restart").click()
            for j,d in enumerate([-90,-45,-90,-90],1):fold(p,j,d)
            before=p.locator("#moves").inner_text();fold(p,2,-90)
            assert "碰到" in p.locator("#status").inner_text() and p.locator("#moves").inner_text()==before
            # Deliberately select the crease the old hint tried to turn.
            p.locator("#joints button").nth(1).click()
            for expected in [3,2,1]:
                p.locator("#hint").click()
                step=re.search(r"折 (\d+) 可调到 ([+−-]?\d+)°，最少还需 (\d+)",p.locator("#hintline").inner_text())
                assert step and int(step[3])==expected
                if expected==3:assert (step[1],step[2])==("3","+90")
                p.locator("#angles").get_by_role("button",name=degree(int(step[2])),exact=True).click()
            assert p.locator("#finish").is_visible()
            p.evaluate("""() => {
                localStorage.setItem('tide-mail-play-v1:index', 'oops');
                localStorage.setItem('tide-mail-play-v1:act:0', 'oops');
            }""")
            p.reload();p.locator("#angles button").last.wait_for()
            assert p.locator("#acttitle").inner_text()=="港口点灯"
            assert p.locator("#moves").inner_text()=="0 次折动"
            assert p.locator("#joints button").first.inner_text()=="折 1 · +45°"
            p.keyboard.press("Tab");assert p.locator("#guide").evaluate("e=>e.matches(':focus-visible')")
            log["views"][name]={"viewport":v,"firstMove":first,"allThreeSolved":True,"singleLampFalseAcceptPrevented":True,"download":True,"reload":True,"restartReplay":True,"selfContactRejected":True,"corruptSaveFallback":True,"keyboardFocus":True,"reportedPoseHintSolved":True,"zoom":True,"nearLampControlsAndExport":True}
            ctx.close()
        browser.close()
        assert not errors,errors
        log["pageErrors"]=errors
        (OUT/"browser.json").write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(log,ensure_ascii=False))
if __name__=="__main__":verify()

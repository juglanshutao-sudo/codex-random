"""Drive the actual offline page; choose the rule from the observed verdict."""
from pathlib import Path
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from verify import facts

ROOT=Path(__file__).resolve().parent

def run(target):
    target.mkdir(parents=True,exist_ok=True)
    def shot(p,name):p.screenshot(path=str(target/(name+".png")),animations="disabled")
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which("chromium") or shutil.which("google-chrome"),args=["--no-sandbox"])
        for small in [False,True]:
            size="mobile" if small else "desktop"
            ctx=browser.new_context(viewport={"width":390 if small else 1360,"height":844 if small else 900},is_mobile=small,has_touch=small,reduced_motion="reduce")
            p=ctx.new_page()
            errors=[];p.on("pageerror",lambda exc:errors.append(str(exc)))
            p.goto(f"http://127.0.0.1:{server.server_port}/index.html");p.evaluate("document.fonts.ready")
            assert p.locator("h1").inner_text()=="末班验票室"
            shot(p,size)
            p.locator("#help").click();assert p.locator("dialog").is_visible()
            p.keyboard.press("Escape")
            # Exercise a malformed seed through the normal UI. Existing game survives.
            p.locator("#shifts").click();p.locator("#seed").fill("-4")
            p.locator("#shiftform button").click();assert p.locator("#modal-error").inner_text()
            p.keyboard.press("Escape")
            p.locator("#submit").click();assert p.locator("#err").inner_text()
            # Make AB punched, then toggle D: H approves both, V only approves the second.
            for i in range(6):
                slot=p.locator(f"#hole-a-{i}")
                if (slot.get_attribute("aria-pressed")=="true") != bool(3 & 1<<i):slot.click()
            p.locator("#hole-b-3").click()
            p.locator("#forecast").click();assert p.locator(".forecast li").count()==2
            p.locator("#vote-p-0-0").click();p.locator("#vote-p-1-1").click()
            p.reload();assert p.locator("#vote-p-1-1").get_attribute("aria-pressed")=="true"
            p.locator("#submit").click()
            evidence=p.locator(".record").inner_text(); assert "排除 1 组" in evidence
            if "保留　并排" in evidence:rule="H"
            else:assert "保留　对座" in evidence;rule="V"
            p.locator("#sign-main").click();assert p.locator("#rule").input_value()==rule
            p.locator("#signform button").click()
            p.locator("#finish").click();assert p.locator("#err").inner_text()
            masks=[int(t.inner_text().split("·")[-1]) for t in p.locator(".final-tickets .ticket-id").all()]
            answers=[int(facts(m)[rule]) for m in masks]
            for i,v in enumerate(answers):p.locator(f"#vote-f-{i}-{v}").click()
            p.locator("#finish").click();assert p.locator(".result-banner h2").inner_text()=="顺利交班"
            shot(p,size+"-win")
            p.reload();assert p.locator(".result-banner h2").inner_text()=="顺利交班"
            p.locator("#replay").click();assert p.locator(".record").count()==0
            # Deliberately sign the only rejected rule from the preceding play.
            wrong="H" if rule=="V" else "V"
            p.locator("#sign").click();p.locator("#rule").select_option(wrong)
            p.locator("#signform button").click()
            wrong_masks=[int(t.inner_text().split("·")[-1]) for t in p.locator(".final-tickets .ticket-id").all()]
            for i,m in enumerate(wrong_masks):p.locator(f"#vote-f-{i}-{int(facts(m)[wrong])}").click()
            p.locator("#finish").click()
            assert p.locator(".result-banner h2").inner_text()=="需要复核"
            assert "签发反例" in p.locator(".result-banner").inner_text()
            if not small:shot(p,"counterexample")
            p.locator("#next").click();assert "一扇隔窗" in p.locator(".chapter").inner_text()
            p.locator("#shifts").click();p.locator("#chapter").select_option("5");p.locator("#seed").fill("42")
            p.locator("#shiftform button").click();p.locator("#allrules").click();assert p.locator(".rules li").count()==10
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            p.evaluate("localStorage.setItem('night-line.office.v1','{bad')")
            p.reload();assert "存档未通过校验" in p.locator("#notice").inner_text()
            p.locator("#vote-p-0-0").click();p.reload();assert not p.locator("#notice").inner_text()
            assert not errors,errors
            print(json.dumps(dict(view=size,viewport=ctx.pages[0].viewport_size,win=dict(rule=rule,masks=masks,answers=answers),loss=dict(rule=wrong,masks=wrong_masks),observed=evidence,checks=["bad seed","partial prediction","draft reload","forecast","win","loss counterexample","replay","next","chapter six aliases","corrupt save recovery","width","no JS errors"]),ensure_ascii=False))
            ctx.close()
        browser.close();server.shutdown()

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",default="evidence")
    run(Path(ap.parse_args().out))

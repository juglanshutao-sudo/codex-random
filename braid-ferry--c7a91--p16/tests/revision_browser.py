"""Extra public-entry verification after the independent systems review."""
import functools, json, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f"http://127.0.0.1:{server.server_port}/"
checks=[]
def selected(p): return p.locator("#word .sel").evaluate_all("(xs)=>xs.map(x=>Number(x.dataset.slot)+1)")
def in_chart(p,a,n):
    assert p.locator("#drawing .rewrite-span").get_attribute("data-start")==str(a)
    assert p.locator("#drawing .rewrite-span").get_attribute("data-size")==str(n)
try:
  with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    p=browser.new_page(viewport={"width":1440,"height":900})
    p.goto(origin)
    p.locator("#word [data-slot='2']").click()
    a=p.get_by_role("button",name="Braid slide at crossings 1–3")
    b=p.get_by_role("button",name="Distant swap at crossings 3–4")
    assert selected(p)==[1,2,3]
    b.hover();assert selected(p)==[3,4];in_chart(p,2,2)
    p.locator("h1").hover();assert selected(p)==[1,2,3]
    a.focus();p.keyboard.press("Tab");assert b.evaluate("e=>e===document.activeElement")
    assert selected(p)==[3,4];in_chart(p,2,2)
    p.screenshot(path=str(root/"evidence/window-focus.png"))
    p.keyboard.press("Enter");assert p.locator("#used").inner_text()=="1 / 4"
    p.locator("#undo").click()
    checks.append("First passage, crossing 3: pointer and keyboard switch live diagram and tokens to crossings 3–4; leaving restores 1–3; Enter applies swap.")
    p.locator("#routes").click();p.locator(".route[data-id=last]").click()
    p.locator("#word [data-slot='2']").click()
    opts=p.locator("#actions button")
    assert opts.count()>=2
    ranges=[]
    for button in opts.all():
        button.focus()
        ranges.append(selected(p))
    assert len({tuple(r) for r in ranges})>=2
    checks.append({"Lantern Reach, crossing 3: distinct focused windows":ranges})
    p.locator("#import").click()
    p.locator("#cert-file").set_input_files(str(root/"evidence/tidal-lock.json"))
    p.locator("#next").click()
    before,after=p.locator(".proof-frame").all()
    assert before.locator(".gap-mark").get_attribute("data-gap")=="0"
    assert after.locator(".proof-word mark").count()==2
    assert after.locator(".rewrite-span").get_attribute("data-start")=="0"
    p.screenshot(path=str(root/"evidence/replay-diff.png"))
    p.locator("#next").click()
    assert [el.locator(".proof-word mark").count() for el in p.locator(".proof-frame").all()]==[3,3]
    p.locator("#next").click()
    before,after=p.locator(".proof-frame").all()
    assert before.locator(".proof-word mark").count()==2
    assert after.locator(".gap-mark").get_attribute("data-gap")=="3"
    p.locator("#prev").click()
    assert [el.locator(".proof-word mark").count() for el in p.locator(".proof-frame").all()]==[3,3]
    p.keyboard.press("Escape")
    checks.append("Verified certificate replay distinguishes insert gap 0/new two, slide three/three, and cancellation two/result gap 3. Previous restores the earlier diff.")
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
    mobile.goto(origin);mobile.locator("#word [data-slot='2']").tap()
    assert mobile.locator(".act-loc").all_text_contents()==["crossings 1–3","crossings 3–4"]
    assert mobile.locator("#drawing .endpoint").first.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)*e.getScreenCTM().a")>=11
    mobile.screenshot(path=str(root/"evidence/mobile-options.png"))
    mobile.get_by_role("button",name="Distant swap at crossings 3–4").tap()
    assert mobile.locator("#used").inner_text()=="1 / 4"
    checks.append("390px touch screen displays both ranges before a tap; endpoint rendered font >=11px; swap executes.")
    mobile.locator("#routes").tap();mobile.locator("#author").tap()
    mobile.locator("#start-word").fill("2 1 2 -1")
    mobile.locator("#end-word").fill("1 2")
    mobile.locator("#budget").fill("1");mobile.locator("#cap").fill("4")
    mobile.get_by_role("button",name="Check and start practice").tap()
    assert "No route within these bounds" in mobile.locator("#design-error").inner_text()
    mobile.locator("#budget").fill("3")
    mobile.screenshot(path=str(root/"evidence/practice-studio.png"))
    mobile.get_by_role("button",name="Check and start practice").tap()
    assert mobile.locator("h1").inner_text()=="Practice passage" and mobile.locator("#par").inner_text()=="2 moves"
    mobile.get_by_role("button",name="Braid slide at crossings 1–3").tap()
    mobile.reload();assert mobile.locator("h1").inner_text()=="Practice passage" and mobile.locator("#used").inner_text()=="1 / 3"
    mobile.locator("#word [data-slot='3']").tap();mobile.get_by_role("button",name="Cancel pair at crossings 3–4").tap()
    with mobile.expect_download() as dl:mobile.get_by_role("button",name="Export certificate").tap()
    custom=json.loads(Path(dl.value.path()).read_text())
    assert custom["format"]=="braid-ferry/practice-1" and custom["spec"]["start"]==[2,1,2,-1]
    p.locator("#import").click()
    def upload(doc):
        p.locator("#cert-file").set_input_files({"name":"custom.json","mimeType":"application/json","buffer":json.dumps(doc).encode()})
    upload({**custom,"spec":{**custom["spec"],"budget":1}})
    p.locator("#verify-error").get_by_text("No route within these bounds",exact=False).wait_for()
    upload(custom)
    p.get_by_text("Verified certificate",exact=True).wait_for()
    p.locator("#next").click();p.locator("#next").click()
    assert p.locator(".proof-frame").last.locator(".gap-mark").get_attribute("data-gap")=="2"
    p.screenshot(path=str(root/"evidence/practice-verified.png"))
    mobile.locator("#routes").tap();mobile.locator(".route[data-id=switchback]").tap()
    mobile.locator("#routes").tap();mobile.locator("#resume-practice").tap()
    assert mobile.locator("#used").inner_text()=="2 / 3"
    checks.append("Touch authored signed words; insufficient budget rejected; shortest distance 2; reload/resume and export succeeded. Fresh context rejected shrunken bounds then verified/replayed portable custom proof.")
    p.keyboard.press("Escape")
    p.locator("#routes").click();p.locator("#author").click()
    p.locator("#start-word").fill("∅");p.locator("#end-word").fill("-3 3")
    p.locator("#budget").fill("1");p.locator("#cap").fill("2");p.locator("#allow-pair").check()
    p.get_by_role("button",name="Check and start practice").click()
    assert p.locator("#par").inner_text()=="1 move"
    assert "within 1 move." in p.locator("#blurb").inner_text()
    assert p.locator("#log-count").text_content()=="0 moves"
    p.get_by_role("button",name="Insert inverse pair").click()
    p.locator("#pair").select_option("-3");p.locator("#apply-pair").click()
    assert p.locator("#log-count").text_content()=="1 move"
    assert p.locator("#notice").inner_text()=="Arrived in 1 move. Your route certificate is ready."
    assert "1 moves" not in p.locator("body").inner_text().lower()
    p.screenshot(path=str(root/"evidence/one-move.png"),full_page=True)
    checks.append("One-move practice ∅ → −3 3: par and budget read 1 move, voyage log changes from 0 moves to 1 move, and arrival reads Arrived in 1 move.")
    print(json.dumps({"browser":browser.version,"checks":checks},indent=2))
    browser.close()
finally:server.shutdown()

"""Concurrent stale-tab regression, portable replay validation and V1 migration."""
import json
import os
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}"
key="orchard.graft-table.v3"
def stored(page):
    return page.evaluate("key=>JSON.parse(localStorage.getItem(key))",key)

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    ctx=browser.new_context(viewport={"width":1200,"height":850})
    a=ctx.new_page();b=ctx.new_page()
    a.goto(url);b.goto(url)
    a.locator('[data-contract="1"]').click()
    a.locator('[data-face="1"]').click();a.locator('[data-pos="17"]').click()
    a.locator("#rest").click()
    expect(a.locator("#season")).to_contain_text("3 / 12")
    kept=stored(a)
    expect(b.locator("#conflict")).to_be_visible()
    expect(b.locator("#rest")).to_be_disabled()
    b.screenshot(path=str(root/"evidence/v2/conflict.png"))
    assert kept["log"]==[{"face":1,"rot":0,"pos":17,"contract":1},{"rest":True}]
    b.locator("#sync").click()
    expect(b.locator("#score")).to_have_text("3")
    expect(b.locator("#restGain")).to_have_text("已满 +0")
    b.locator("#rest").click()
    expect(b.locator("#status")).to_contain_text("树液已满（+0）")
    assert stored(a)["log"][:2]==kept["log"]
    a.locator("#sync").click()
    # Queue both real button writes behind a held Web Lock, before either storage event.
    a.evaluate("""key=>{window.lockReady=false;navigator.locks.request(key,()=>new Promise(r=>{
        window.unlock=r;window.lockReady=true}));}""",key)
    a.wait_for_function("window.lockReady")
    a.locator("#rest").click();b.locator("#rest").click()
    a.evaluate("window.unlock()")
    expect(b.locator("#conflict")).to_be_visible()
    assert len(stored(b)["log"])==4
    assert stored(b)["log"][:3]==kept["log"]+[{"rest":True}]
    # A stale tab's reset or handoff cannot overwrite the winning save.
    expect(b.locator("#restart")).to_be_disabled()
    b.locator("#transfer").click();b.locator("#inspect").click()
    expect(b.locator("#accept")).to_be_hidden();b.locator("#dismiss").click()
    b.locator("#sync").click()
    assert a.locator("#season").inner_text()==b.locator("#season").inner_text()
    a.locator("#transfer").click()
    text=a.locator("#record").input_value()
    # Another browser context starts with empty storage. Import must replay every move.
    other=browser.new_context(viewport={"width":390,"height":844},has_touch=True)
    c=other.new_page();c.goto(url)
    c.locator("#transfer").tap()
    for bad in ["x",json.dumps({"format":"graft-table/9","seed":1,"log":[]}),
                json.dumps({"seed":1,"log":[{"face":2,"pos":0,"rot":0}]}),
                json.dumps({"seed":1601,"log":[{"rest":True},{"rest":True,"contract":1}]})]:
        c.locator("#record").fill(bad);c.locator("#inspect").tap()
        expect(c.locator("#accept")).to_be_hidden()
        assert stored(c) is None
    c.locator("#record").fill(text);c.locator("#inspect").tap()
    expect(c.locator("#receipt")).to_contain_text("4 / 12 手")
    c.screenshot(path=str(root/"evidence/v3/handoff-mobile.png"))
    c.locator("#accept").tap();expect(c.locator("#handoff")).to_be_hidden()
    c.reload();expect(c.locator("#score")).to_have_text(a.locator("#score").inner_text())
    assert stored(c)["log"]==stored(a)["log"]
    c.locator("#rest").tap()
    expect(c.locator("#season")).to_contain_text("6 / 12")
    assert len(stored(c)["log"])==5 and len(stored(a)["log"])==4
    # Existing position: cancelling a verified replacement preserves the saved bytes.
    before=stored(c);c.on("dialog",lambda d:d.dismiss())
    c.locator("#transfer").tap();c.locator("#record").fill(text);c.locator("#inspect").tap()
    c.locator("#accept").tap();assert stored(c)==before
    # Historic V1 session has no format or contracts. Migrate through a normal action.
    historic=json.loads((root/"evidence/browser.json").read_text())["replay"]
    old=browser.new_context();d=old.new_page();d.goto(url)
    legacy=json.dumps({"seed":historic["seed"],"log":historic["log"][:11]})
    d.evaluate("v=>localStorage.setItem('orchard.graft-table.v1',v)",legacy)
    d.reload();expect(d.locator("#season")).to_contain_text("12 / 12")
    d.locator("#rest").click();expect(d.locator("#end")).to_be_visible()
    assert d.evaluate("localStorage.getItem('orchard.graft-table.v1')")==legacy
    assert stored(d)["log"][:-1]==historic["log"][:11]
    f=old.new_page();f.goto(url);expect(f.locator("#score")).to_have_text(d.locator("#score").inner_text())
    volatile=browser.new_context()
    volatile.add_init_script("Object.defineProperty(navigator,'locks',{value:undefined})")
    v=volatile.new_page();v.goto(url);v.locator("#rest").click()
    expect(v.locator("#status")).to_contain_text("内存")
    assert stored(v) is None
    v.locator("#transfer").click()
    assert len(json.loads(v.locator("#record").input_value())["log"])==1
    print(json.dumps({"offline_memory_exported":True,"stale_tab_preserved":kept["log"],"simultaneous_requests":2,"committed_requests":1,
        "handoff":json.loads(text),"continued_on_receiver":len(stored(c)["log"]),"rejected_imports":4,
        "cancelled_import_preserved":True,"legacy_prefix_migrated":11,"legacy_original_preserved":True,
        "full_sap_display":"已满 +0"},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()

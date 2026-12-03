"""Two-tab acceptance tests. Run from the project directory."""
import argparse
import json
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

args = argparse.ArgumentParser()
args.add_argument("--output", type=Path, required=True)
args = args.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def ready(page):
    page.locator("#openSave:enabled").wait_for()

def opened(page, url):
    page.goto(url)
    ready(page)

def make(page, name, old, target, method, edges, motif):
    for key, value in {"name": name, "old": old, "target": target, "edges": edges, "motifs": motif}.items():
        page.locator("#"+key).fill(str(value))
    page.locator(f'label:has([value="{method}"])').click()
    page.locator("form button").click()
    page.locator("#save").click()
    ready(page)

def check(page, index):
    page.locator("#steps input").nth(index).check()
    ready(page)

def checks(page):
    return page.locator("#steps input").evaluate_all("(xs)=>xs.flatMap((el,i)=>el.checked?[i+1]:[])")

def title(page):
    return page.locator("#sheetName").inner_text()

def reload(page):
    page.reload()
    ready(page)

server = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    context = browser.new_context(viewport={"width":1280, "height":880})
    a, b = context.new_page(), context.new_page()
    opened(a, url)
    make(a, "Waist", 24, 21, "k2tog", 1, "6-9,15-18")
    check(a, 0)
    opened(b, url)
    assert title(b) == "Waist" and checks(b) == [1]
    make(a, "New sleeve", 60, 69, "M1", 0, "")
    check(b, 1)
    reload(a)
    reload(b)
    assert title(a) == "New sleeve" and checks(a) == []
    assert title(b) == "Waist" and checks(b) == [1,2]
    print("Replaced active garment in A; old tab B checked its second segment. Independent reloads: New sleeve 0 done; Waist 2 done.")
    other = context.new_page()
    opened(other, url)
    assert title(other) == "New sleeve", "autosave in old tab changed global last paper"
    check(a, 2)
    check(other, 3)
    assert other.locator("#conflict").is_visible() and checks(other) == [4]
    assert other.locator("#save").is_disabled()
    assert other.locator("#conflict").evaluate("(e)=>e.getBoundingClientRect().top>=0 && e.getBoundingClientRect().bottom<=innerHeight && document.activeElement===e")
    other.screenshot(path=out / "conflict.png")
    reload(a)
    assert checks(a) == [3]
    other.locator("#keepCopy").click()
    ready(other)
    assert title(other) == "New sleeve（副本）" and checks(other) == [4]
    reload(a)
    assert title(a) == "New sleeve" and checks(a) == [3]
    print("Same worksheet, two revisions: late implicit save conflicted; local step 4 preserved in a new copy; original kept only step 3.")
    # A stale explicit save with no new local checks must also compare revisions.
    a.locator("#save").click()
    ready(a)
    c = context.new_page()
    opened(c, url)
    assert title(c) == title(a)
    check(a, 4)
    c.locator("#save").click()
    ready(c)
    assert c.locator("#conflict").is_visible()
    c.locator("#useLatest").click()
    ready(c)
    assert title(c) == title(a) and checks(c) == [3,5]
    print("Stale explicit Save detected conflict; opening latest restored steps 3 and 5.")
    # Two copies of the same revision attempt writes concurrently in the same origin.
    for tab, index in [(a,5), (c,6)]:
        tab.evaluate("""i=>{
          window.writeGate=new BroadcastChannel('test-concurrent-save');
          writeGate.onmessage=()=>{
            document.querySelectorAll('#steps input')[i].click();
            window.writeStarted=true;
          };
        }""",index)
    b.evaluate("new BroadcastChannel('test-concurrent-save').postMessage('go')")
    for tab in [a,c]:
        tab.wait_for_function("window.writeStarted === true")
    ready(a)
    ready(c)
    assert sum(t.locator("#conflict").is_visible() for t in [a,c]) == 1
    print("Concurrent independent tabs with one base revision: exactly one commit and one conflict.")
    # Fail an actual IndexedDB update, export local progress, verify old persisted data.
    reload(b)
    b.evaluate("""() => {
      const put=IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put=function(...args){
        if(this.name==='papers') throw new DOMException('injected quota','QuotaExceededError');
        return put.apply(this,args);
      };
    }""")
    check(b, 2)
    assert "不可用" in b.locator("#notice").inner_text()
    with b.expect_download() as download:
        b.locator("#export").click()
    download.value.save_as(out/"failed-save-export.json")
    recovery=json.loads((out/"failed-save-export.json").read_text())
    assert recovery["config"]["name"] == "Waist" and recovery["completedSteps"] == [1,2,3]
    reload(b)
    assert checks(b) == [1,2]
    print("Injected quota failure: local export retained steps 1/2/3, committed Waist still held 1/2.")
    b.locator("#openSave").click()
    b.locator("#library[open]").wait_for()
    assert b.locator("#libraryList button").count()==3
    b.screenshot(path=out/"workbook.png")
    b.locator("#libraryList button").filter(has=b.get_by_text("New sleeve",exact=True)).click()
    ready(b)
    assert title(b)=="New sleeve" and len(checks(b))==3
    b.locator("#openSave").click()
    b.locator("#libraryList button").filter(has=b.get_by_text("Waist",exact=True)).click()
    ready(b)
    assert checks(b)==[1,2]
    b.screenshot(path=out/"waist-desktop.png")
    phone=context.new_page()
    phone.set_viewport_size({"width":390,"height":844})
    opened(phone,url)
    assert title(phone)=="Waist" and checks(phone)==[1,2]
    phone.screenshot(path=out/"waist-mobile.png")
    phone.locator("#openSave").click()
    phone.locator("#library[open]").wait_for()
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.locator("#libraryList button").filter(has=phone.get_by_text("New sleeve（副本）",exact=True)).click()
    ready(phone)
    assert checks(phone)==[4]
    reload(b)
    reload(phone)
    assert title(b)=="Waist" and title(phone)=="New sleeve（副本）"
    print("Named library: Waist, New sleeve, New sleeve（副本） individually selectable. Same Waist [1,2] checked at 1280 and 390 px; switching and reloading kept separate papers.")
    legacy=browser.new_context()
    previous={"kind":"motif-workpaper","version":1,
              "config":{"name":"V1 scarf","old":24,"target":27,"edges":1,"motifs":"6–9, 15–18","method":"kfb"},
              "done":[0,2,2,999]}
    legacy.add_init_script("localStorage.setItem('motif-shaping:pattern:1',"+json.dumps(json.dumps(previous))+")")
    old=legacy.new_page()
    opened(old,url)
    assert title(old)=="V1 scarf" and checks(old)==[1,3]
    check(old,1)
    reload(old)
    assert checks(old)==[1,2,3] and json.loads(old.evaluate("localStorage.getItem('motif-shaping:pattern:1')"))==previous
    print("Legacy V1 migrated once with valid step IDs; original preserved, new progress survived reload.")
    browser.close()
server.shutdown()

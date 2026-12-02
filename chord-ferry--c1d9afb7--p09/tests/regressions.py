"""Reproduce the three V1 findings through real Chromium. With --baseline, require all to fail."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright

BASE=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--baseline",action="store_true")
parser.add_argument("--app-root",type=Path,default=BASE)
parser.add_argument("--output",type=Path)
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def act(page,ticket):
    page.keyboard.press(str(ticket))
    assert page.locator("#sail").is_enabled()
    page.keyboard.press("Enter")

def select(page,route):
    page.locator("#book").click()
    page.locator(f'[data-route="{route}"]').click()

def book(page):
    page.locator("#book").click()
    status=page.locator(".book-entry small").all_text_contents()
    page.keyboard.press("Escape")
    return status

def restart(page):
    page.locator("#restart").click()
    page.locator("#confirm-restart").click()

with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=args.app_root)) as http, sync_playwright() as pw:
    Thread(target=http.serve_forever,daemon=True).start()
    origin=f"http://127.0.0.1:{http.server_port}/"
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    result={}
    ctx=browser.new_context()
    a,b=ctx.new_page(),ctx.new_page()
    a.goto(origin);b.goto(origin)
    for ticket in (2,3,1):act(a,ticket)
    select(b,1);act(b,3)
    a.reload()
    result["parallel"]=book(a)[:2]
    ctx.close()
    result["repaired"]=[]
    for value in (None,[100],[1,2,1]):
        ctx=browser.new_context();page=ctx.new_page()
        page.goto(origin)
        # Install a genuine V1 fixture before creating a new app instance.
        old={"version":1,"current":0,"paths":{"0":[1,2,0]},"records":({"0":value} if value else {})}
        page.evaluate("(data)=>{localStorage.clear();sessionStorage.clear();localStorage.setItem('chord-ferry.save.v1',JSON.stringify(data));}",old)
        page.reload()
        result["repaired"].append(book(page)[0])
        ctx.close()
    ctx=browser.new_context()
    ctx.add_init_script("""window.starts=[]; const start=OscillatorNode.prototype.start;
    OscillatorNode.prototype.start=function(...args){window.starts.push(this.frequency.value);return start.apply(this,args);};
    const resume=AudioContext.prototype.resume;
    AudioContext.prototype.resume=async function(){await new Promise(r=>setTimeout(r,450));return resume.call(this);};""")
    page=ctx.new_page();page.goto(origin)
    for mode in ("stop","change","replay"):
        page.evaluate("window.starts=[]");page.locator("#listen").click()
        if mode=="change":page.locator('[data-pick="1"]').click()
        else:page.locator("#listen").click()
        if mode=="replay":page.locator("#listen").click()
        page.wait_for_timeout(850)
        result[mode]=len(page.evaluate("window.starts"))
        if "Stop" in page.locator("#listen").inner_text():page.locator("#listen").click()
    ctx.close()
    if not args.baseline:
        # Two simultaneous games of the same route finish in opposite cost order.
        ctx=browser.new_context();first,second=ctx.new_page(),ctx.new_page()
        first.goto(origin);second.goto(origin)
        for ticket in (2,3):act(first,ticket);act(second,ticket)
        act(first,1);act(second,2)
        result["concurrentBest"]=book(second)[0]
        result["currentExpensive"]=second.locator(".win-record").inner_text()
        assert "10 travel" in result["currentExpensive"] and result["concurrentBest"]=="Best 6 travel"
        # A partial checkpoint is independent of the other tab's record and route focus.
        select(second,1);act(second,3);select(first,0);restart(first);act(first,2)
        first.reload();second.reload()
        result["tabCheckpoints"]=[(p.locator("#route-name").inner_text(),p.locator("#landing").inner_text()) for p in (first,second)]
        assert all("02" in s for _,s in result["tabCheckpoints"])
        assert [n for n,_ in result["tabCheckpoints"]]==["Stillwater","Lantern Reach"]
        ctx.close()
        # A single incorrectly labelled witness must not become a zero-cost best.
        ctx=browser.new_context();page=ctx.new_page();page.goto(origin)
        page.evaluate("""()=>{localStorage.setItem('chord-ferry.save.v2.0.path','[1,2,1]');
        localStorage.setItem('chord-ferry.save.v2.0.best.0','[1,2,1]');
        localStorage.setItem('chord-ferry.save.v2.0.best.6','[1,2,0]');}""")
        page.reload();assert book(page)[0]=="Best 6 travel"
        restart(page);assert book(page)[0]=="Best 6 travel"
        ctx.close()
        ctx=browser.new_context()
        ctx.add_init_script("""Storage.prototype.setItem=function(){throw new DOMException('Unavailable','QuotaExceededError')};""")
        page=ctx.new_page();page.goto(origin);act(page,2);act(page,3);act(page,1)
        assert book(page)[0]=="Best 6 travel"
        assert "Session only" in page.locator("#save-state").inner_text()
        result["writeBlocked"]="Session-only play reached a six-travel cadence"
        ctx.close()
    browser.close()
checks=[result["parallel"]==["Best 6 travel","At landing 1"],result["repaired"]==["Best 6 travel"]*3,(result["stop"],result["change"],result["replay"])==(0,0,6)]
print(json.dumps(result,indent=2))
if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n')
assert checks==([False]*3 if args.baseline else [True]*3),checks

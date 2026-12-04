"""Independent exact Amber Vault acceptance for Firefox or Linux Playwright WebKit."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import tempfile
from playwright.sync_api import expect, sync_playwright
PIN="2cb25abb990d5c673b575d37a2c48078cc350a00"
TREE="5f7d6763eacf4317d24382c1f30111eac8d9bb11"
KEY="amber-vault.cabinet.v2."
LEGACY="amber-vault.cabinet.v1"
DIR={k:"Arrow"+name for k,name in zip("URDL",("Up","Right","Down","Left"),strict=True)}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

@contextmanager
def serve(src):
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=src)) as service:
        Thread(target=service.serve_forever,daemon=True).start()
        try:yield f"http://127.0.0.1:{service.server_port}/"
        finally:service.shutdown()

def context(browser,origin,errors,**opts):
    ctx=browser.new_context(**opts)
    def route(r):
        if r.request.url.startswith(origin):
            r.continue_()
        else:
            errors.append("outside origin "+r.request.url)
            r.abort()
    ctx.route("**/*",route)
    return ctx

def page(ctx,url,errors):
    p=ctx.new_page()
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(url)
    expect(p.locator("#name")).not_to_be_empty()
    return p

def key(p,tape):
    for ch in tape:p.keyboard.press(DIR[ch])

def room(p,number):
    p.locator("#chambers").click()
    p.locator("dialog .row").nth(number-1).click()
    expect(p.locator("#chapter")).to_have_text(f"Chamber {number:02d} / 05")

def text(p,id,expected,timeout=5000):
    expect(p.locator("#"+id)).to_have_text(expected,timeout=timeout)

def scope(p):
    return {x:p.locator("#"+x).inner_text() for x in ("name","steps","record","status","resultDesc")}

def primary(browser,url,errors,out):
    c=context(browser,url,errors,viewport={"width":1150,"height":870})
    a=page(c,url,errors);b=page(c,url,errors)
    a.locator("#guide").click();expect(a.locator("dialog")).to_be_visible()
    key(a,"U");text(a,"steps","14")
    a.keyboard.press("Escape")
    expect(a.locator("dialog")).to_be_hidden()
    key(a,"U");text(a,"steps","13")
    # The observer is left on a different replay; native cross-tab storage events must update
    # the best record in both directions without rewriting either tab's on-screen board.
    key(b,"UDUURRRR")
    text(b,"resultDesc","Sealed 1 of 1 in 8 steps.")
    text(a,"record","Best 8 steps");text(a,"steps","13")
    before=scope(a)
    key(a,"URRRR")
    text(a,"resultDesc","Sealed 1 of 1 in 6 steps.")
    text(b,"record","Best 6 steps");text(b,"resultDesc","Sealed 1 of 1 in 8 steps.")
    remote_readback=scope(b)
    room(b,2);key(b,"R");text(b,"steps","17")
    a.reload();b.reload()
    text(a,"name","The Receiving Hall");text(a,"resultDesc","Sealed 1 of 1 in 6 steps.")
    text(b,"name","The Dogleg");text(b,"steps","17")
    fresh=page(c,url,errors);text(fresh,"name","The Dogleg");text(fresh,"steps","17")
    room(fresh,1);text(fresh,"record","Best 6 steps");text(fresh,"resultDesc","Sealed 1 of 1 in 6 steps.")
    fresh.screenshot(path=out/"native-best-record.png")
    retained=[scope(x) for x in [a,b,fresh]]
    c.close()
    return {"remote_best_8_did_not_move_observer":before,"remote_best_6_kept_8_step_board":remote_readback,"reload_and_new_tab":retained}

def legacy_and_denial(browser,url,errors,out):
    c=context(browser,url,errors,viewport={"width":390,"height":844})
    p=page(c,url,errors)
    legacy=' {"selected":1,"runs":["UURRR","R","","",""],"bests":["UURRRR",null,null,null,null]} '
    p.evaluate("([prefix,key,v])=>{sessionStorage.removeItem(prefix+'selected');localStorage.removeItem(prefix+'selected');localStorage.setItem(key,v)}",[KEY,LEGACY,legacy])
    p.reload();text(p,"name","The Dogleg");text(p,"steps","17")
    room(p,1);text(p,"steps","9");text(p,"record","Best 6 steps")
    assert p.evaluate("k=>localStorage.getItem(k)",LEGACY)==legacy
    p.add_init_script(script="""(() => {
      const set=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){
        if (this===window.localStorage && k.startsWith('amber-vault.cabinet.v2.')) throw new DOMException('QA write refusal','QuotaExceededError');
        return set.call(this,k,v);
      };
    })();""")
    p.reload();text(p,"steps","9")
    p.locator("#undo").click();text(p,"steps","10");text(p,"record","Session only")
    room(p,2);text(p,"steps","17");room(p,1);text(p,"steps","10")
    untouched=page(c,url,errors)
    room(untouched,1);text(untouched,"steps","9");text(untouched,"record","Best 6 steps")
    assert p.evaluate("k=>localStorage.getItem(k)",LEGACY)==legacy
    assert p.evaluate("k=>localStorage.getItem(k)",KEY+"run.0") is None
    p.screenshot(path=out/"native-session-only.png",full_page=True)
    data={"same_tab_memory_after_failed_write":scope(p),"fresh_reopen_underlying_legacy":scope(untouched),"legacy_verbatim":True}
    c.close()
    return data

def pointer_and_recovery(browser,url,errors,out):
    c=context(browser,url,errors,viewport={"width":390,"height":844},device_scale_factor=2)
    p=page(c,url,errors)
    p.get_by_role("button",name="Move up").click()
    # On receiving hall the keeper has just moved to column 2 row 4; click adjacent c3/r4 using scaled coordinates.
    p.locator("#board").click(position={"x":p.locator("#board").bounding_box()["width"]*2.5/9,
                                        "y":p.locator("#board").bounding_box()["height"]*3.5/7})
    text(p,"steps","12")
    p.locator("#restart").click()
    key(p,"URRRRULL")
    p.keyboard.press("h");text(p,"rewind","Rewind 1 step")
    p.locator("#rewind").click();text(p,"steps","7")
    key(p,"LL");text(p,"resultTitle","Recovery required.")
    p.locator("#hint").click();text(p,"rewind","Rewind 2 steps")
    p.locator("#rewind").click();expect(p.locator("#result")).to_be_hidden()
    p.reload();text(p,"steps","7")
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    snap=scope(p);c.close()
    return {"compact_view_desktop_pointer_not_touch":True,"dead_end_and_terminal_recovery":snap}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("engine",choices=["firefox","webkit"])
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    report={"commit":PIN,"tree":TREE,"engine":a.engine,"platform":"Linux trusted host (desktop media, no phone; Linux WebKit is not Safari)","tests":{}}
    errors=[]
    try:
        with sync_playwright() as p,serve(a.source.resolve()) as url:
            engine=getattr(p,a.engine)
            opts={"firefox_user_prefs":{"network.dns.disablePrefetch":True,"network.prefetch-next":False,"network.http.speculative-parallel-limit":0}} if a.engine=="firefox" else {}
            browser=engine.launch(**opts)
            report["version"]=browser.version
            for f in (primary,legacy_and_denial,pointer_and_recovery):
                report["tests"][f.__name__]=f(browser,url,errors,a.out)
            assert not errors,errors
            report["pass"]=True
            browser.close()
    except Exception as e:
        report["pass"]=False;report["error"]=str(e)
        raise
    finally:
        report["errors"]=errors
        (a.out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))

"""Exercise damaged-primary recovery, interrupted commits and disk persistence in Chromium."""
import hashlib
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import expect, sync_playwright

root=Path(__file__).resolve().parents[1]
key="orchard.graft-table.v3"
legacy="orchard.graft-table.v1"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}"
def ready(page):
    expect(page.locator("html")).to_have_attribute("data-ready","true")
def tab(ctx):
    p=ctx.new_page();p.goto(url);ready(p);return p
def jsvalue(p,k):
    return p.evaluate("k=>localStorage.getItem(k)",k)
def journal(p,op="read",value=None):
    return p.evaluate("""([op,v])=>new Promise((ok,fail)=>{
      const o=indexedDB.open('graft-table-journal',1);o.onsuccess=()=>{
        const d=o.result,t=d.transaction('saves',op==='put'?'readwrite':'readonly'),s=t.objectStore('saves');
        const r=op==='put'?s.put(v,'current'):op==='archive'?s.getAll(IDBKeyRange.bound('recovery/','recovery/\\uffff')):s.get('current');
        t.oncomplete=()=>{d.close();ok(r.result)};t.onabort=()=>fail(t.error);
      };o.onerror=()=>fail(o.error);
    })""",[op,value])
def load(p):
    p.reload();ready(p)
def snapshot(p):
    return journal(p),jsvalue(p,key),jsvalue(p,legacy)
def enter_damage(p,bad,mirror=None,old=None):
    journal(p,"put",bad)
    p.evaluate("""([k,m,l,o])=>{if(m!==null)localStorage.setItem(k,m);if(o!==null)localStorage.setItem(l,o)}""",[key,mirror,legacy,old])
    load(p);expect(p.locator("#recoveryBanner")).to_be_visible()
def pick(p,name):
    p.locator(f'#sources input[value="{name}"]').check()
def receipt(p,turn):
    expect(p.locator("#season")).to_contain_text(f"{turn+1} / 12" if turn<12 else "收成已结")
def current(p):
    return json.loads(journal(p))
def abort_next_primary_write(page):
    # Abort after the pending put succeeds, before transaction commit.
    page.evaluate("""() => {
        const original = IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put = function(value, key) {
            const request = original.apply(this, arguments);
            if (this.name === 'saves' && key === 'current') {
                IDBObjectStore.prototype.put = original;
                request.addEventListener('success', () => this.transaction.abort());
            }
            return request;
        };
    }""")

def run():
    reports={}
    with TemporaryDirectory() as profile, sync_playwright() as pw:
        def reopen():
            return pw.chromium.launch_persistent_context(
                profile, executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),
                args=["--no-sandbox"], viewport={"width":1280,"height":900})
        ctx=reopen()
        reports["browser"]=ctx.browser.version
        a=tab(ctx)
        a.locator('[data-contract="1"]').click();a.locator('[data-face="1"]').click();a.locator('[data-pos="17"]').click()
        for i in range(2,5):a.locator("#rest").click();receipt(a,i)
        previous=current(a);mirror=jsvalue(a,key);bad='{"format":"graft-table/3","log":['
        old=json.dumps({"seed":81,"log":[{"rest":True}]})
        assert jsvalue(a,legacy) is None
        # Only damage the primary. The mirror retains its original bytes.
        enter_damage(a,bad)
        before=snapshot(a)
        assert before==(bad,mirror,None)
        a.locator("#rest").evaluate("button => button.click()")
        assert snapshot(a)==before
        protected_digest=hashlib.sha256(jsvalue(a,key).encode()).hexdigest()
        assert protected_digest==hashlib.sha256(mirror.encode()).hexdigest()
        expect(a.locator("#new")).to_be_disabled();expect(a.locator("#rest")).to_be_disabled()
        a.locator("#openRecovery").click();expect(a.locator('#sources')).to_contain_text("4 / 12 手 · 3 分")
        expect(a.locator('#applyRecovery')).to_be_disabled()
        pick(a,"mirror");a.locator("#cancelRecovery").click()
        assert before==snapshot(a) and journal(a,"archive")==[]
        a.locator("#openRecovery").click();pick(a,"mirror")
        with a.expect_download() as download:a.locator("#rawDownload").click()
        raw=json.loads(Path(download.value.path()).read_text())["records"][0]["sources"]
        assert raw=={"journal":bad,"mirror":mirror}
        # Change only the offered mirror in this tab so no storage event can warn the UI.
        a.evaluate("([k,v])=>localStorage.setItem(k,v)",[key,old])
        a.locator("#applyRecovery").click()
        expect(a.locator("#repairStatus")).to_contain_text("变化")
        assert journal(a)==bad and jsvalue(a,key)==old and not journal(a,"archive")
        a.evaluate("([k,v])=>localStorage.setItem(k,v)",[key,mirror])
        a.locator("#reloadSources").click()
        expect(a.locator("#repairStatus")).to_contain_text("确认后将原件")
        expect(a.locator('#sources input[value="mirror"]')).not_to_be_checked()
        pick(a,"mirror")
        abort_next_primary_write(a)
        a.locator("#applyRecovery").click();expect(a.locator("#repairStatus")).to_contain_text("未能安全保存")
        assert before==snapshot(a) and not journal(a,"archive")
        ctx.close();ctx=reopen();a=tab(ctx)
        expect(a.locator("#recoveryBanner")).to_be_visible()
        assert snapshot(a)==before and not journal(a,"archive")
        a.locator("#openRecovery").click();pick(a,"mirror")
        a.locator("#applyRecovery").click();receipt(a,4);expect(a.locator("#repair")).to_be_hidden()
        assert current(a)["log"]==previous["log"] and journal(a,"archive")[0]["sources"]==raw
        load(a);receipt(a,4)
        score=int(a.locator("#score").inner_text())
        assert score==3
        with a.expect_download() as download:a.locator("#archive").click()
        assert json.loads(Path(download.value.path()).read_text())["records"][0]["sources"]==raw
        a.locator("#rest").click();receipt(a,5)
        five=current(a)
        assert five["seed"]==previous["seed"] and five["log"]==previous["log"]+[{"rest":True}]
        assert json.loads(jsvalue(a,key))==five
        abort_next_primary_write(a)
        a.locator("#rest").click()
        expect(a.locator("#status")).to_contain_text("内存")
        assert current(a)==five and json.loads(jsvalue(a,key))==five
        ctx.close();ctx=reopen();a=tab(ctx);receipt(a,5)
        assert current(a)==five and json.loads(jsvalue(a,key))==five
        a.locator("#rest").click();receipt(a,6);load(a);receipt(a,6)
        assert current(a)["log"]==five["log"]+[{"rest":True}]
        reports["interruption"]={"aborted_recovery_reopened_with_original_mirror":True,
                                 "aborted_sixth_move_reopened_at":len(five["log"]),
                                 "retried_sixth_move_persisted":True}
        reports["same_journal_recovery"]={"original_turns":len(previous["log"]),"original_mirror_sha256":hashlib.sha256(mirror.encode()).hexdigest(),"mirror_sha256_after_rest_attempt":protected_digest,"cancel_preserved":True,"reopened_score":score,"continued_turns":len(five["log"]),"raw_bundle_roundtrip":True,"source_reread_without_notification":True,"aborted_transaction_rolled_back":True}

        # Two tabs both authorize different outcomes at the same broken revision.
        enter_damage(a,bad,mirror,old);b=tab(ctx)
        for page,name in [(a,"legacy"),(b,"new")]:
            page.locator("#openRecovery").click();pick(page,name)
        watcher=tab(ctx)
        watcher.evaluate("""key=>{navigator.locks.request(key,()=>new Promise(r=>window.releaseGate=r))}""",key)
        watcher.wait_for_function("typeof window.releaseGate==='function'",polling=25)
        for n,page in enumerate((a,b),1):
            page.locator("#applyRecovery").click()
            watcher.wait_for_function("async ([k,n])=>(await navigator.locks.query()).pending.filter(x=>x.name===k).length===n",arg=[key,n],polling=25)
        watcher.evaluate("window.releaseGate()")
        receipt(a,1);expect(b.locator("#applyRecovery")).to_be_disabled()
        expect(b.locator("#repairStatus")).to_contain_text("变化")
        assert len(journal(b,"archive"))==2 and current(b)["seed"]==81
        b.locator("#reloadSources").click();receipt(b,1)
        reports["concurrent_choices"]={"submissions":2,"new_archives":1,"winner":"legacy","stale_new_game_blocked":True}

        ctx.close()
    return reports

try:
    print(json.dumps(run(),ensure_ascii=False,indent=2))
finally:
    server.shutdown()

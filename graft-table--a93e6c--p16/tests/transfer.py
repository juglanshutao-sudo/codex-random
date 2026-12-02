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

def journal(page):
    return page.evaluate("""() => new Promise((resolve,reject) => {
        const open=indexedDB.open('graft-table-journal');
        open.onerror=()=>reject(open.error);
        open.onsuccess=()=>{
            const db=open.result;
            const read=db.transaction('saves').objectStore('saves').get('current');
            read.onsuccess=()=>{db.close();resolve(read.result ? JSON.parse(read.result) : null);};
            read.onerror=()=>reject(read.error);
        };
    })""")


def check_race(ctx, pages, order):
    """Both pages submit the fourth move; derive roles from the committed season contract."""
    observer = ctx.new_page()
    observer.goto(url)
    before = stored(observer)
    assert len(before["log"]) == 3
    pages["A"].locator('[data-contract="0"]').click()
    pages["B"].locator('[data-contract="1"]').click()

    # The third page neither plays nor mutates storage. Its event count detects
    # duplicate writes even if two records happened to have the same log length.
    observer.evaluate("""key => {
        window.savedRevisions = [];
        window.addEventListener('storage', event => {
            if (event.key === key) window.savedRevisions.push(JSON.parse(event.newValue).revision);
        });
        navigator.locks.request(key, () => new Promise(release => { window.releaseGate = release; }));
    }""", key)
    observer.wait_for_function("typeof window.releaseGate === 'function'", polling=25)
    try:
        for count, label in enumerate(order, 1):
            pages[label].locator("#rest").click()
            observer.wait_for_function("""async ([key, count]) => {
                const snapshot = await navigator.locks.query();
                return snapshot.pending.filter(lock => lock.name === key).length === count;
            }""", arg=[key,count], polling=25)
    finally:
        observer.evaluate("window.releaseGate()")
    # A barrier after both queued writers ensures that their save attempts have completed.
    observer.evaluate("key => navigator.locks.request(key, () => {})", key)
    saved = journal(observer)
    observer.wait_for_function(
        "([key,revision])=>JSON.parse(localStorage.getItem(key))?.revision===revision",
        arg=[key,saved["revision"]], polling=25)
    assert saved == stored(observer)
    assert saved["log"][:-1] == before["log"]
    assert saved["revision"] != before["revision"]
    actions = {"A": {"rest": True}, "B": {"rest": True, "contract": 1}}
    matches = [name for name, action in actions.items() if saved["log"][-1] == action]
    assert len(matches) == 1
    won = matches[0]
    lost = "B" if won == "A" else "A"
    winner, loser = pages[won], pages[lost]
    expect(winner.locator("#conflict")).to_be_hidden()
    expect(winner.locator("#season")).to_contain_text("5 / 12")
    expect(loser.locator("#conflict")).to_be_visible()
    expect(loser.locator("#season")).to_contain_text("4 / 12")
    for control in ("#rest", "#new", "#restart"):
        expect(loser.locator(control)).to_be_disabled()
    assert loser.locator(".cell.legal").count() == 0
    loser.locator("#transfer").click()
    assert json.loads(loser.locator("#record").input_value())["log"] == before["log"]
    loser.locator("#inspect").click()
    expect(loser.locator("#accept")).to_be_hidden()
    loser.locator("#dismiss").click()
    loser.locator("#sync").click()
    expect(loser.locator("#conflict")).to_be_hidden()
    expect(loser.locator("#season")).to_contain_text("5 / 12")
    loser.locator("#transfer").click()
    assert json.loads(loser.locator("#record").input_value())["log"] == saved["log"]
    loser.locator("#dismiss").click()
    assert journal(observer) == stored(observer) == saved
    observer.wait_for_function("window.savedRevisions.length > 0", polling=25)
    revisions = observer.evaluate("window.savedRevisions")
    assert revisions == [saved["revision"]]
    observer.close()
    return {"request_order": list(order), "winner": won, "loser": lost,
            "simultaneous_requests": len(order), "committed_writes": len(revisions),
            "saved_turns": len(saved["log"]), "stale_actions_blocked": True}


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
    # Repeat from the identical three-move storage state, once in each queue order.
    reverse_ctx=browser.new_context(storage_state=ctx.storage_state())
    reversed_pages={name:reverse_ctx.new_page() for name in ("A","B")}
    for tab in reversed_pages.values():
        tab.goto(url)
    assert journal(reversed_pages["A"]) is None  # Previous V3 storage-only snapshot.
    races=[check_race(ctx, {"A":a, "B":b}, ("A","B")),
           check_race(reverse_ctx, reversed_pages, ("B","A"))]
    assert {race["winner"] for race in races} == {"A","B"}
    # Simulate a delayed previous-release mirror overwriting the notification key.
    # The database read on reload and the next CAS must still use committed move four.
    mirror_page=reversed_pages["A"]
    committed=journal(mirror_page)
    mirror_page.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))",[key,kept])
    mirror_page.reload()
    expect(mirror_page.locator("#season")).to_contain_text("5 / 12")
    mirror_page.locator("#rest").click()
    expect(mirror_page.locator("#season")).to_contain_text("6 / 12")
    assert journal(mirror_page)["log"] == committed["log"]+[{"rest":True}]
    reverse_ctx.close()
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
    failures={
        "missing_locks":"Object.defineProperty(navigator,'locks',{value:undefined})",
        "indexeddb_denied":"IDBFactory.prototype.open=()=>{throw Error('DB denied')}",
        "lock_rejected":"LockManager.prototype.request=()=>Promise.reject(Error('lock denied'))",
        "transaction_aborted":"""const original=IDBDatabase.prototype.transaction;
            IDBDatabase.prototype.transaction=function(...args){
                const tx=original.apply(this,args);
                if(args[1]==='readwrite') queueMicrotask(()=>tx.abort());
                return tx;
            };""",
    }
    for name,script in failures.items():
        volatile=browser.new_context()
        volatile.add_init_script(script)
        v=volatile.new_page();v.goto(url);v.locator("#rest").click()
        expect(v.locator("#status")).to_contain_text("内存")
        assert stored(v) is None
        v.locator("#transfer").click()
        assert len(json.loads(v.locator("#record").input_value())["log"])==1
        volatile.close()
    print(json.dumps({"offline_memory_exported":True,"stale_tab_preserved":kept["log"],"simultaneous_requests":2,"committed_requests":1,"races":races,"failed_persistence_exported":list(failures),"stale_mirror_ignored":True,"prior_v3_migrated":True,
        "handoff":json.loads(text),"continued_on_receiver":len(stored(c)["log"]),"rejected_imports":4,
        "cancelled_import_preserved":True,"legacy_prefix_migrated":11,"legacy_original_preserved":True,
        "full_sap_display":"已满 +0"},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()

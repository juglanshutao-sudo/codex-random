"""Reproduce the V1 second-tab loss, same-service race, migration and denied writes."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from shutil import which
from playwright.sync_api import sync_playwright
from play import ROOT, QuietHTTP


def main():
    with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHTTP,directory=str(ROOT))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/"
        b=pw.chromium.launch(executable_path=which("chromium"),args=["--no-sandbox"])
        c=b.new_context()
        a,z=c.new_page(),c.new_page()
        a.goto(url);z.goto(url)
        a.locator("[data-r='0']").click();a.locator("#step").click();a.locator("#step").click()
        a.wait_for_function("document.querySelector('#result').innerText.includes('Service complete')")
        z.locator("#boardSelect").select_option("1")
        a.reload()
        assert a.locator("#boardSelect").input_value()=="0" and "Service complete" in a.locator("#result").inner_text()
        z.locator("[data-r='1']").click();z.reload()
        assert z.locator("#boardSelect").input_value()=="1" and z.locator("#cost").inner_text()=="1"
        print("Cross-tab: A finished 1, B switched to and edited 2. Reload A preserved frame 2/2, plan, medal and tab position.")
        z.locator("#boardSelect").select_option("0");z.locator("#reset").click()
        a.wait_for_function("document.getElementById('cost').textContent==='0'")
        assert "✓" in a.locator("#boardSelect option").first.inner_text()
        # Hold the actual Web Lock, then queue competing flips against the SAME revision.
        a.evaluate("""() => {navigator.locks.request('last-ladder-porter.2.0.writer',()=>new Promise(r=>window.release=r));}""")
        a.wait_for_function("!!window.release")
        a.locator("[data-r='0']").click();z.locator("[data-r='0']").click()
        assert a.locator("#cost").inner_text()=="0"
        a.evaluate("window.release()")
        for page in (a,z):
            page.wait_for_function("document.getElementById('cost').textContent==='1'")
            assert "✓" in page.locator("#boardSelect option").first.inner_text()
        data=a.evaluate("JSON.parse(localStorage.getItem('last-ladder-porter.2.0.plan'))")
        assert data["plan"]==[0] and data["history"]==[[1]]
        print("Same-service simultaneous edits: one committed, stale second command discarded, both views match; restart preserved medal.")
        a.locator("#boardSelect").select_option("2");a.locator("#step").click()
        a.wait_for_function("document.querySelector('.person').innerText.includes('In transit')")
        assert "In transit" in a.locator(".person").first.inner_text()
        assert "ticket: C → A" in a.locator("#readout").inner_text()
        a.locator("#step").click();a.locator("#step").click()
        a.wait_for_function("document.querySelector('.person').innerText.includes('At ')")
        assert "At " in a.locator(".person").first.inner_text() and "Next to depart" in a.locator(".person").nth(1).inner_text()
        print("Mid-traveller, arrival, next traveller and mobile-readable ticket destinations verified.")
        legacy=b.new_context();p=legacy.new_page();p.goto(url)
        p.evaluate("""localStorage.setItem('last-ladder-porter.1',JSON.stringify({version:1,index:0,saves:[{plan:[0],history:[[1]],tick:2,done:true}]}))""")
        p.reload();assert 'Service complete' in p.locator("#result").inner_text()
        p.locator("#edit").click();p.wait_for_function("document.querySelector('#total').innerText==='0 / 2'");p.reload()
        assert p.locator("#cost").inner_text()=="1" and '✓' in p.locator("#boardSelect option").first.inner_text()
        # Origin forbids any local writes; preserve an in-memory draft through navigation.
        denied=b.new_context()
        denied.add_init_script("Storage.prototype.setItem = () => {throw new DOMException('denied','QuotaExceededError')}")
        d=denied.new_page();d.goto(url)
        d.locator("[data-r='0']").click();d.wait_for_function("document.querySelector('#cost').innerText==='1'");d.locator("#boardSelect").select_option("1");d.locator("#boardSelect").select_option("0")
        assert d.locator("#cost").inner_text()=="1" and "unavailable" in d.locator("#saveState").inner_text()
        print("Migrated V1 completion and draft. Denied storage retained editable in-memory progress across boards.")
        b.close();server.shutdown()


if __name__=="__main__":
    main()

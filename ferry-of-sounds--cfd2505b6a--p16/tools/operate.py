"""Exercise the shipped game through the rendered controls, and preserve captures."""
from pathlib import Path
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = root / "evidence"
log = []
layout = []
def measure_words(page,width,case,stage):
    readings = page.locator(".sheet > table tbody td, .phon").evaluate_all("""nodes => nodes.map(node => {
        const range=document.createRange();
        range.selectNodeContents(node);
        const rects=Array.from(range.getClientRects());
        const frame=(node.matches("td") ? node : node.parentElement).getBoundingClientRect();
        const lines=new Set(rects.map(rect => rect.top)).size;
        const fits=rects.every(rect => rect.left >= Math.max(0,frame.left)-0.5 &&
            rect.right <= Math.min(innerWidth,frame.right)+0.5);
        return {word:node.textContent,lines,fits};
    })""")
    assert readings and all(r["lines"]==1 and r["fits"] for r in readings), (
        width,case,stage,[r for r in readings if r["lines"]!=1 or not r["fits"]])
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    layout.append({"viewport":width,"case":case,"stage":stage,"readings_checked":len(readings),
        "longest":max((r["word"] for r in readings),key=len),"max_lines":max(r["lines"] for r in readings),
        "all_within_parent_and_viewport":True,
        "nashira_instances":sum(r["word"]=="nashira" for r in readings)})

plans = [
    ("lift","arch",1,"0",["tamuchi","chiri"]),
    ("round","hush",2,"0",["mosu","shiru"]),
    ("burst","close",0,"1",["tsakan","lun"]),
]
class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietFiles, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for width,height,tag in [(1360,900,"desktop"),(375,812,"phone"),(320,740,"narrow")]:
        page=browser.new_page(viewport={"width":width,"height":height}, device_scale_factor=1)
        errors=[]
        def capture(path):
            if tag!="narrow":
                page.screenshot(path=str(path))
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
        page.locator("#guide").focus()
        page.keyboard.press("Enter")
        assert page.locator("dialog").is_visible()
        page.keyboard.press("Escape")
        assert not page.locator("dialog").is_visible()
        assert page.locator("[data-port='1']").is_disabled()
        for n,(a,b,ask,verdict,picks) in enumerate(plans):
            page.locator("#examine").click()
            assert "选满" in page.locator("#message").inner_text()
            def card(s): page.locator(f"[data-card='{s}']").click()
            def query(i): page.locator(f"[data-ask='{i}']").click()
            if n==0:
                card("hiss");card("lift")
                page.locator("#examine").click()
                assert "反例" in page.locator("#message").inner_text()
                card("hiss");card("lift")
                query(0)
                assert "都能解释" in page.locator("#message").inner_text()
            card(a);card(b)
            if n==0:
                page.locator("#examine").click()
                assert "区分" in page.locator("#message").inner_text()
            # Probe both orders before obtaining the diagnostic observation.
            before_asking = page.locator("[data-row]").count()
            for q in range(3):
                page.locator(f"[data-probe='{q}']").click()
            expected_hits = [1,1,0][n]
            assert f"{expected_hits} 个" in page.locator(".domain").inner_text()
            page.locator(f"[data-probe='{ask}']").click()
            comparison = page.locator(".comparison")
            def paths():
                return [cell.all_inner_texts() for cell in [
                    comparison.locator(f"tbody tr td:nth-child({column}) .phon") for column in (2,3)
                ]]
            expected = [
                [["soke","soki","sochi"],["soke","soke","soki"]],
                [["nasi","nasu","nasu"],["nasi","nashi","nashu"]],
                [["tom","tsom","tson"],["tom","ton","tson"]],
            ][n]
            assert paths()==expected
            comparison.locator("caption").scroll_into_view_if_needed()
            page.locator("#probe-replay").click()
            assert all(len(side)==1 for side in paths())
            page.locator("#probe-replay").focus()
            page.keyboard.press("Enter")
            assert all(len(side)==2 for side in paths())
            page.reload()
            assert all(len(side)==2 for side in paths())
            page.locator("#probe-replay").click()
            assert paths()==expected
            assert page.locator("[data-row]").count()==before_asking
            assert page.locator(f"[data-ask='{ask}']").is_enabled()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            log.append({"viewport":[width,height],"case":n+1,"probe_paths":paths(),
                        "distinguishing_roots":expected_hits,"predictions_only":True,
                        "replay_and_refresh":True})
            if n in (0,2):
                page.locator("#probe-desk").evaluate("node => node.scrollIntoView({block:'start'})")
                capture(out/f"{tag}-probe-{n+1}.png")
            query(ask)
            # Exercise all current dictionary rows while both probe columns are open.
            if width<=375:
                for q in range(3):
                    if page.locator(f"[data-ask='{q}']").is_enabled():
                        query(q)
                if n==1:
                    page.get_by_role("button",name="沙纹",exact=True).click()
                    page.locator(".sheet > table").evaluate("node=>node.scrollIntoView({block:'center'})")
                    page.screenshot(path=str(out/f"ledger-stone-{width}.png"))
                measure_words(page,width,n+1,"ledger and parallel traces")
                page.get_by_role("button",name=["灯罩","潮眼","渡钱"][n],exact=True).click()
            page.locator(f"[data-verdict='{1-int(verdict)}']").click()
            page.locator("#examine").click()
            assert any(s in page.locator("#message").inner_text() for s in ["反例","另一种"])
            page.locator(f"[data-verdict='{verdict}']").click()
            if n==0:
                page.reload()
                assert page.locator(f"[data-card='{a}']").get_attribute("aria-pressed")=="true"
                if tag=="desktop":
                    page.evaluate("window.scrollTo(0,0)")
                else:
                    page.locator(".bench").scroll_into_view_if_needed()
                capture(out/f"{tag}-workspace.png")
                if tag=="phone":
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=str(out/"phone-ledger.png"))
            page.locator("#examine").click()
            assert page.locator(".envelope").count()==2
            if width<=375:
                measure_words(page,width,n+1,"sealed choices")
            page.locator("#stamp").click()
            assert "各需" in page.locator("#message").inner_text()
            for j,w in enumerate(picks):
                page.locator(".envelope").nth(j).get_by_role("button",name=w,exact=True).click()
            if n==0:
                alt=page.locator(".envelope").first.get_by_role("button").first
                alt.click()
                page.locator("#stamp").click()
                assert "预测与封签不合" in page.locator("#message").inner_text()
                page.locator(".envelope").first.get_by_role("button",name=picks[0],exact=True).click()
            page.locator("#stamp").click()
            assert ("本册归档" if n<2 else "三渡归档") in page.locator(".ending h3").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if width<=375:
                measure_words(page,width,n+1,"archive and parallel traces")
            if n==2:
                assert paths()==expected
                assert "0 个" in page.locator(".domain").inner_text()
                page.locator("[data-probe='2']").click()
                assert "岸鸟" in comparison.locator("caption").inner_text()
                page.locator("[data-probe='0']").click()
            log.append({"viewport":[width,height],"case":n+1,"ending":page.locator(".resultnote").inner_text(),"chain":[a,b],"picks":picks})
            if n<2: page.locator("#next").click()
        capture(out/f"{tag}-ending.png")
        page.locator("#retry").click()
        a,b,q,v,answers=plans[2]
        card(b);card(a);query(q)
        page.locator("[data-verdict='1']").click()
        page.locator("#examine").click()
        for j,w in enumerate(answers):
            page.locator(".envelope").nth(j).get_by_role("button",name=w,exact=True).click()
        page.locator("#stamp").click()
        page.locator("[data-port='1']").click()
        page.locator("#retry").click()
        page.reload()
        previous = page.locator("details.resultnote")
        previous.locator("summary").click()
        assert "mosu、shiru" in previous.inner_text()
        assert page.locator("[data-port='1']").inner_text().endswith("✓")
        capture(out/f"{tag}-retrial.png")
        page.locator("[data-port='2']").click()
        assert all("✓" in tab.inner_text() for tab in page.locator("[data-port]").all())
        page.locator("#again").click()
        assert page.locator("[data-port='1']").is_disabled()
        assert page.locator("button.card[aria-pressed=true]").count()==0
        assert not errors,errors
        log.append({"viewport":[width,height],"keyboard_manual":"passed","saved_resume":"passed","alternative_order_and_restart":"passed","page_errors":errors})
        page.close()
    browser.close()
server.shutdown()
server.server_close()
(out/"v4-layout.json").write_text(json.dumps(layout,ensure_ascii=False,indent=2)+"\n")
(out/"ui-run.json").write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(log,ensure_ascii=False))

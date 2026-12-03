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
    for width,height,tag in [(1360,900,"desktop"),(375,812,"phone")]:
        page=browser.new_page(viewport={"width":width,"height":height}, device_scale_factor=1)
        errors=[]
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
                page.screenshot(path=str(out/f"{tag}-probe-{n+1}.png"))
            query(ask)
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
                page.screenshot(path=str(out/f"{tag}-workspace.png"))
                if tag=="phone":
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=str(out/"phone-ledger.png"))
            page.locator("#examine").click()
            assert page.locator(".envelope").count()==2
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
            if n==2:
                assert paths()==expected
                assert "0 个" in page.locator(".domain").inner_text()
                page.locator("[data-probe='2']").click()
                assert "岸鸟" in comparison.locator("caption").inner_text()
                page.locator("[data-probe='0']").click()
            log.append({"viewport":[width,height],"case":n+1,"ending":page.locator(".resultnote").inner_text(),"chain":[a,b],"picks":picks})
            if n<2: page.locator("#next").click()
        page.screenshot(path=str(out/f"{tag}-ending.png"))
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
        page.screenshot(path=str(out/f"{tag}-retrial.png"))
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
(out/"ui-run.json").write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(log,ensure_ascii=False))

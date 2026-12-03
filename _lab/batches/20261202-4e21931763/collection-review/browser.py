"""Walk the extracted catalogue in Chromium. Call with the unpacked ZIP root."""
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit
import sys
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

root = Path(sys.argv[1]).resolve()
slots = {f.parent.name[-3:]: (f.parent, json.loads(f.read_bytes())) for f in root.glob("*--p??/project.json")}
assert len(slots) == 16
expected = Counter(m["category"] for _, m in slots.values())
report = {"categories": expected, "mismatches": [], "pages": {}, "errors": []}
with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"])
    for width, height in [(1280, 900), (390, 844)]:
        pg = browser.new_page(viewport={"width": width, "height": height})
        pg.goto(base)
        pg.locator("article").first.wait_for()
        assert pg.locator("article").count() == 16
        assert pg.evaluate("document.documentElement.scrollWidth===innerWidth")
        for cat, count in expected.items():
            pg.locator(f'button[data-cat="{cat}"]').click()
            cards = pg.locator("article:visible")
            assert cards.count() == count
            assert set(cards.evaluate_all("a=>a.map(el=>el.dataset.cat)")) == {cat}
            assert pg.locator("#total").inner_text() == f"{count} 项"
        pg.locator(".filters button").first.click()
        if width == 1280:
            for slot, (folder, meta) in sorted(slots.items()):
                card = pg.locator("#"+slot)
                assert card.locator("h2").inner_text() == meta["title"]
                assert card.get_attribute("data-cat") == meta["category"]
                for key, a in [("demo", card.locator("a.demo")), ("review", card.locator("nav a").last)]:
                    target = unquote(urlsplit(a.evaluate("e=>e.href")).path).lstrip("/")
                    if target != folder.name+"/"+meta[key]:
                        report["mismatches"].append([slot,key,target,folder.name+"/"+meta[key]])
                card.locator("summary").click()
                if (meta["run"] not in card.locator("code").inner_text()
                        or card.locator("small").inner_text() != f'{meta["status"]} · {meta["version"]}'):
                    report["mismatches"].append([slot,"status, version or run"])
        pg.close()
    for slot, (folder, meta) in sorted(slots.items()):
        url = base + folder.name+"/"+meta["demo"]
        pg = browser.new_page()
        pg.on("pageerror", lambda e, s=slot: report["errors"].append([s,str(e)]))
        pg.on("response", lambda r, s=slot: report["errors"].append([s,r.status,r.url]) if r.status>=400 else None)
        if meta["demo"].endswith(".html"):
            res = pg.goto(url, wait_until="networkidle")
            assert res.ok and pg.locator("body").inner_text().strip()
            report["pages"][slot] = [res.status,pg.title()]
        else:
            res = pg.request.get(url)
            assert res.ok and res.body()
            report["pages"][slot] = [res.status,res.headers["content-type"]]
        pg.close()
    pg = browser.new_page()
    pg.goto(base+slots["p09"][0].name+"/index.html#T1-3-bx.0.0", wait_until="networkidle")
    body = pg.locator("body").inner_text()
    assert "55" in body and "月牙岬" in body, body[:600]
    report["game_route"] = "T1-3-bx.0.0: 月牙岬, 55"
    pg.goto(base)
    pg.locator("article").first.wait_for()
    downloads = []
    pg.on("download", lambda d: downloads.append(d.suggested_filename))
    pg.locator("article nav a").nth(1).click()
    pg.wait_for_timeout(300)
    report["markdown_navigation"] = {"download":downloads,"url":pg.url.removeprefix(base)}
    browser.close()
    server.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=2))
raise SystemExit(int(bool(report["errors"] or report["mismatches"])))

"""Open a shipped index directly from disk. Exercise filters, evidence and a game."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
from pathlib import Path
import shutil
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

parser = ArgumentParser(description=__doc__)
parser.add_argument("page", type=Path)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--loopback", action="store_true", help="Use a local static server if this browser blocks file URLs.")
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
path = args.page.resolve()
url = path.as_uri()
server = None
host = None
if args.loopback:
    root = path.parents[3]
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root))
    host = f"127.0.0.1:{server.server_port}"
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://{host}/" + path.relative_to(root).as_posix()
report = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    for name, width, height in [("desktop", 1380, 930), ("phone", 375, 812)]:
        tab = browser.new_page(viewport={"width": width, "height": height})
        network, errors = [], []
        tab.on("request", lambda req: network.append(req.url) if req.url.startswith(("http:", "https:")) and urlparse(req.url).netloc != host else None)
        tab.on("pageerror", lambda exc: errors.append(str(exc)))
        tab.goto(url, wait_until="load")
        assert tab.locator(".work:visible").count() == 16
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert tab.locator("img").evaluate_all("imgs=>imgs.every(i=>i.complete && i.naturalWidth>0)")
        anchors = tab.locator("a[href]").evaluate_all("links=>links.map(a=>a.href)")
        def exists(anchor):
            location = unquote(urlparse(anchor).path)
            return ((root / location.lstrip("/")) if server else Path(location)).is_file()
        missing = [a for a in anchors if not exists(a)]
        assert not missing, missing
        tab.screenshot(path=str(args.out / f"showroom-{name}.png"))
        tab.context.set_offline(True)
        visible = {}
        for choice in tab.locator(".filters button:not([data-filter=all])").all():
            cat = choice.get_attribute("data-filter")
            choice.click()
            ids = tab.locator(".work:visible").evaluate_all("articles=>articles.map(a=>a.id)")
            assert len(ids) == int(choice.text_content().split()[-1])
            assert tab.locator("#count").text_content() == f"{len(ids)} 项作品"
            assert choice.get_attribute("aria-pressed") == "true"
            visible[cat] = ids
        tab.locator("[data-filter=B]").click()
        project = tab.locator("#P11")
        project.locator("summary").click()
        assert project.locator("code").is_visible()
        assert project.get_by_role("link", name="独立复验").is_visible()
        tab.screenshot(path=str(args.out / f"showroom-{name}-game.png"))
        tab.context.set_offline(False)
        with tab.expect_navigation():
            project.get_by_role("link", name="作品入口").click()
        assert tab.title().startswith("错字家谱")
        tab.go_back(wait_until="load")
        tab.locator("[data-filter=all]").click()
        assert tab.locator(".work:visible").count() == 16
        assert not network and not errors, (network, errors)
        report[name] = {"viewport": [width, height], "visible_by_category":visible,
                        "local_anchors":len(anchors),"open_game_title":"错字家谱","page_errors":errors,
                        "offline_filter_and_expand":True, "external_web_requests":network,"transport":"localhost" if server else "file", "fit":True}
        tab.close()
    browser.close()
if server:
    server.shutdown()
    server.server_close()
print(json.dumps(report, ensure_ascii=False, indent=2))

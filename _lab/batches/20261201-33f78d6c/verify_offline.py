"""Exercise the three distributed ZIP files in Chromium with external networking disabled."""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from package_web import PROJECTS, ROOT


def interact(page, project):
    if project.startswith("fault-garden"):
        page.locator("#hint").click()
        page.locator("#applyTip").click()
        page.locator("#fire").click()
        assert page.locator("#undo").is_enabled()
        return page.locator("#message").inner_text()
    if project.startswith("bridgecut"):
        page.locator("#all").click()
        assert int(page.locator("#bridgeCount").inner_text()) > 0
        page.locator("#zoom").click()
        assert page.locator("#panbar").is_visible()
        with page.expect_download() as result:
            page.locator("#export").click()
        payload = Path(result.value.path()).read_text()
        assert "<svg" in payload and "path" in payload
        return result.value.suggested_filename
    page.locator('[data-cell="26"]').click()  # F4
    assert page.locator("#place").is_enabled()
    page.locator("#reply summary").click()
    page.wait_for_function("document.querySelector('#variation').hasAttribute('data-move')")
    reply = page.locator("#variation").inner_text()
    assert reply
    page.locator("#place").click()
    assert page.locator("#undo").is_enabled()
    return reply


def main():
    results = []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
        browser = api.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        for project in PROJECTS:
            bundle = ROOT / project / "offline.zip"
            dest = Path(tmp) / project
            with ZipFile(bundle) as archive:
                archive.extractall(dest)
            context = browser.new_context()
            external = []
            def only_local(route):
                if urlsplit(route.request.url).hostname != "127.0.0.1":
                    external.append(route.request.url)
                    route.abort()
                else:
                    route.continue_()
            context.route("**/*", only_local)
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=dest)) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
                    result = interact(page, project)
                finally:
                    server.shutdown()
                    thread.join()
            assert not errors and not external, (errors, external)
            results.append(dict(project=project, chromium=browser.version, sha256=sha256(bundle.read_bytes()).hexdigest(),
                                page_title=page.title(), observed=result))
            context.close()
        browser.close()
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

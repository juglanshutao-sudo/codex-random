"""Operate the five unpacked offline editions with Playwright and local Chromium."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import shutil
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
NAMES = ["sieve-passport", "seed-circuit", "vein-garden", "ink-neighbor", "graft-table"]


def operate(page, name):
    if name == "sieve-passport":
        original = page.locator("#name").input_value()
        page.locator("#examples").select_option("1")
        assert page.locator("#name").input_value() != original
        return "changed the active laboratory sample"
    if name in {"seed-circuit", "graft-table"}:
        page.locator("#rules").click()
        assert page.locator("dialog[open]").is_visible()
        page.locator("#close").click()
        assert not page.locator("dialog[open]").count()
        if name == "seed-circuit":
            page.locator('[data-pit="3"]').click()
            page.locator("#act").click()
            page.locator("#act").click()
            page.wait_for_function('document.querySelector("#round").textContent === "02"')
            return "sowed, harvested and advanced to round two"
        page.locator('[data-contract="1"]').click()
        page.locator('.die[data-face="4"]').click()
        for _ in range(4):
            if page.locator(".cell.legal").count():
                break
            page.locator("#rotate").click()
        occupied = page.locator(".occupied").count()
        page.locator(".cell.legal").first.click()
        page.wait_for_function('n => document.querySelectorAll(".occupied").length === n', arg=occupied + 1)
        return "grafted a die and grew the saved orchard"
    if name == "vein-garden":
        seed = page.locator("#seed").input_value()
        page.locator("#shuffle").click()
        assert page.locator("#seed").input_value() != seed
        return "generated a new seeded leaf"
    cases = page.locator("#cases")
    candidates = cases.locator("option").evaluate_all("(nodes) => nodes.map(n => n.value)")
    changed = next(value for value in candidates if value and value != cases.input_value())
    previous = page.locator("body").inner_text()
    cases.select_option(changed)
    assert cases.input_value() == changed and page.locator("body").inner_text() != previous
    for link in page.locator("a[download]").all():
        with page.expect_download() as saved:
            link.click()
        with saved.value.path().open(encoding="utf-8", newline="") as exported:
            assert sum(1 for _ in csv.DictReader(exported)) == 1800
    return "classified a different digit and read both 1,800-row CSVs"


def main():
    with TemporaryDirectory() as temp, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"), headless=True,
                                             args=["--no-sandbox", "--disable-dev-shm-usage"])
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temp))
        Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}/"
        for name in NAMES:
            dest = Path(temp) / name
            with ZipFile(HERE / "downloads" / (name + ".zip")) as archive:
                archive.extractall(dest)
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("requestfailed", lambda request: errors.append(request.url))
            context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin)
                          else route.abort())
            page.goto(origin + name + "/index.html", wait_until="load")
            for href in page.locator("a[href]").evaluate_all("(links) => links.map(a => a.href)"):
                if href.startswith(origin) and "#" not in href:
                    assert page.request.get(href).ok, href
            result = operate(page, name)
            assert not errors, (name, errors)
            print(f"{name}: {result} from the ZIP with only local HTTP permitted")
            context.close()
        browser.close()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()

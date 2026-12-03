"""Optional image checks; the statistical experiment needs no browser packages."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for label, w, h in [("desktop", 1180, 920), ("mobile", 390, 844)]:
        page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        page.goto(url+"demo.html")
        page.locator("#count").select_option("20")
        assert page.locator("#n20").is_visible() and not page.locator("#n8").is_visible()
        page.locator("#count").select_option("8")
        assert page.locator("#n8").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#offset").select_option("0.02")
        assert page.locator('table[data-offset="0.02"]').is_visible()
        page.locator("#offset").select_option("0.00025")
        details = page.locator("#n8 details").nth(2)
        details.locator("summary").click()
        assert "52/684" in details.locator("table").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        details.locator("summary").click()
        page.screenshot(path=root/f"evidence/{label}.png", full_page=True)
        assert page.request.get(url+"evidence/coverage.csv").ok
        page.close()
    browser.close()
server.shutdown()

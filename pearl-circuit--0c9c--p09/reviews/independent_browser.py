"""Independent phone interaction and keyboard reachability probe."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

root = Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever, daemon=True).start()
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = b.new_page(viewport={"width":390,"height":844}, has_touch=True)
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    def edge(a, b):
        return page.locator('[aria-label^="'+a+' to '+b+',"]')
    for a, z in [('A1','B1'),('A1','A2'),('B1','B2')]:
        edge(a,z).tap()
    assert 'turns too soon' in page.locator('#feedback').inner_text()
    page.locator('#undo').tap()
    page.reload()
    assert edge('A1','B1').get_attribute('aria-label').endswith('line')
    assert edge('B1','B2').get_attribute('aria-label').endswith('empty')
    page.locator('#redo').tap()
    assert 'turns too soon' in page.locator('#feedback').inner_text()
    page.locator('#next').tap()
    page.locator('#prev').tap()
    assert 'turns too soon' in page.locator('#feedback').inner_text()
    reached = {0}
    queue = [0]
    for i in queue:
        for key in ('ArrowUp','ArrowRight','ArrowDown','ArrowLeft'):
            page.locator('.edge').nth(i).focus()
            page.keyboard.press(key)
            j = int(page.locator('.edge:focus').get_attribute('data-edge'))
            if j not in reached:
                reached.add(j)
                queue.append(j)
    count = page.locator('.edge').count()
    print(f"Black neighbor fault, undo/reload/redo, level restore passed. Keyboard reach {len(reached)}/{count}.")
    assert len(reached) == count
    b.close()

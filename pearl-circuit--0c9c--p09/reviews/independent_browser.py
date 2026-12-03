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
    # Independent exhaustive enumeration through A1 gave this 16-edge simple loop.
    route = "A1 B1 C1 C2 D2 E2 E3 D3 C3 B3 B4 B5 A5 A4 A3 A2 A1".split()
    for touch in (False, True):
        ctx = b.new_context(viewport={"width":390 if touch else 1300, "height":844 if touch else 900},
                            has_touch=touch, is_mobile=touch)
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        def hit(a, z):
            pair = sorted((a,z), key=lambda cell: (int(cell[1:]),cell[0]))
            target = edge(*pair)
            target.tap() if touch else target.click()
        page.locator('#cross').click()
        hit('A1','B1')
        marks = page.locator('.edge').evaluate_all("(es) => es.map(e=>e.getAttribute('aria-label'))")
        page.locator('#hint').click()
        msg = page.locator('#feedback').inner_text()
        assert msg.startswith('A1') and 'no legal shape' in msg, msg
        assert marks == page.locator('.edge').evaluate_all("(es) => es.map(e=>e.getAttribute('aria-label'))")
        page.locator('#undo').click()
        page.locator('#draw').click()
        for a, z in zip("D4 E4 E5 D5".split(), "E4 E5 D5 D4".split()):
            hit(a,z)
        hit('A1','A2')
        assert 'closes too early' in page.locator('#feedback').inner_text()
        page.locator('#restart').click()
        page.locator('#clear').click()
        for a,z in zip(route, route[1:]):
            hit(a,z)
        assert 'Loop complete' in page.locator('#feedback').inner_text()
        page.reload()
        assert '1 / 6' in page.locator('#progress').inner_text()
        print('Blocked clue hint preserves marks; closed component plus open segment detected; first puzzle solved and restored.', 'touch' if touch else 'mouse')
        ctx.close()
    b.close()

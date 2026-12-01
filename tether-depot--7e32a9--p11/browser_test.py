"""Exercise the local game in desktop and touch-sized Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=root)) as server, sync_playwright() as playwright:
    Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/"
    chromium = playwright.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    desktop = chromium.new_page(viewport={"width": 1440, "height": 1030})
    desktop.goto(address)
    expect(desktop.locator('#rope-size')).to_have_text('0 / 1 rope lengths')
    desktop.keyboard.press('ArrowRight')
    expect(desktop.locator('#status')).to_have_text('All crates loaded.')
    desktop.get_by_role('button', name='Next bay').click()
    desktop.get_by_role('button', name='Hint').click()
    expect(desktop.locator('#status')).to_have_text('Try right next.')
    desktop.get_by_role('button', name='Pillar Ring').click()
    desktop.keyboard.press('ArrowRight')
    desktop.keyboard.press('ArrowRight')
    desktop.keyboard.press('ArrowDown')
    expect(desktop.locator('#rope-size')).to_have_text('3 / 6 rope lengths')
    desktop.screenshot(path=root / 'evidence' / 'desktop.png', full_page=True)
    desktop.get_by_role('button', name='Undo').click()
    expect(desktop.locator('#moves')).to_have_text('2 moves')
    desktop.get_by_text('Replay', exact=True).click()
    desktop.get_by_label('Move sequence for this bay').fill('BAD')
    desktop.get_by_role('button', name='Load replay').click()
    expect(desktop.locator('#status')).to_have_text('Invalid replay direction.')
    expect(desktop.locator('#moves')).to_have_text('2 moves')
    desktop.get_by_label('Move sequence for this bay').fill('RRDULLDDRRDRULUR')
    desktop.get_by_role('button', name='Load replay').click()
    expect(desktop.locator('#status')).to_have_text('Replay loaded. All crates delivered.')
    desktop.reload()
    expect(desktop.locator('#progress')).to_have_text('2 / 4 cleared')
    print('Desktop: keyboard, win, next bay, hint, undo, rejected and valid replay, saved progress')
    mobile = chromium.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    mobile.goto(address)
    mobile.get_by_role('button', name='Double Intake').tap()
    mobile.get_by_role('button', name='Down', exact=True).tap()
    mobile.get_by_role('button', name='Right', exact=True).tap()
    expect(mobile.locator('#moves')).to_have_text('2 moves')
    assert mobile.locator('body').evaluate('(b) => b.scrollWidth') == 390
    mobile.screenshot(path=root / 'evidence' / 'mobile.png', full_page=True)
    print('Mobile: touch controls and board in 390px without horizontal overflow')
    print('Chromium', chromium.version)
    chromium.close()

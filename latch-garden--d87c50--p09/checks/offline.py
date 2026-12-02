"""Start on loopback, admit only the game's local files, then disconnect for play."""
import json
import os
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from browser import Quiet
from solve import ROOT, load_chambers, stats

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        context = browser.new_context(viewport={'width':320,'height':640},has_touch=True,is_mobile=True)
        page = context.new_page(); urls=[]; page.on('request',lambda request:urls.append(request.url))
        context.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin) else route.abort())
        page.goto(origin); context.set_offline(True)
        for direction in stats(load_chambers()[0]['rows'])['route']:
            page.locator(f'[data-dir="{direction}"]').tap()
        assert page.locator('#dialog-title').inner_text()=='In bloom.'
        assert all(url.startswith(origin) for url in urls)
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        print(json.dumps({'viewport':'320×640','loopback_launch_disconnected_clear':True,'external_requests':0,'overflow':False,'files':[url[len(origin):] or 'index.html' for url in urls]},indent=2))
        browser.close()
    server.shutdown()

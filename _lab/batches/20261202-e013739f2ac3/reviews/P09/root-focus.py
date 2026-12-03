"""Independently operate the game through keyboard focus, including one replay."""
from pathlib import Path
import sys, shutil
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as api:
    b=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    p=b.new_page(viewport=dict(width=1280,height=900))
    p.goto('http://127.0.0.1:%d/index.html'%server.server_port)
    move=p.locator('#map .gridkey').first
    move.focus()
    print('before:', p.evaluate('document.activeElement.outerHTML.slice(0,130)'))
    p.keyboard.press('Enter')
    print('after:', p.evaluate('document.activeElement.tagName'),p.locator('#lognum').inner_text())
    p.locator('#replay').click()
    print('replay:',p.locator('#status').inner_text())
    b.close()

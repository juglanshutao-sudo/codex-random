"""Independently extract and run the distributed single HTML page; allow no external URLs."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile
import json, os, shutil, hashlib
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
archive=root/'downloads/kiln-shelf-offline.zip'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with TemporaryDirectory(prefix='p15-package-') as tmp, ZipFile(archive) as z, sync_playwright() as pw:
    assert sorted(z.namelist())==['Kiln-Shelf.html','LICENSE','START.txt']
    z.extractall(tmp)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp))
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844})
    requests=[];errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.on('request',lambda r:requests.append(r.url))
    path=Path(tmp)/'Kiln-Shelf.html'
    file_open=False
    try:
        page.goto(path.as_uri(),timeout=5000)
        file_open=page.locator('.tile').count()==9
    except Exception: pass
    if not file_open:
        page.close()
        page=browser.new_page(viewport={"width":390,"height":844})
        requests.clear()
        page.on("request",lambda r:requests.append(r.url))
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(f'http://127.0.0.1:{server.server_port}/Kiln-Shelf.html')
    assert page.locator('.tile').count()==9
    for _ in range(3):
        page.locator('#hint').click()
        text=page.locator('#feedback').inner_text()
        page.locator('#turn' if '顺转' in text else '#flip').click()
    assert page.locator('.stars .on').count()==3
    assert not errors
    assert all(r.startswith(('file:','data:',f'http://127.0.0.1:{server.server_port}/')) for r in requests)
    resources=[r for r in requests if not r.startswith('data:')]
    assert len(resources)==1,resources
    print(json.dumps({'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'bytes':archive.stat().st_size,
      'members':z.namelist(),'localFileOpened':file_open,'loadedDocuments':len(resources),'externalRequests':0,
      'reopenedFirstShelfStars':3,'pageErrors':errors},indent=2))
    browser.close();server.shutdown()

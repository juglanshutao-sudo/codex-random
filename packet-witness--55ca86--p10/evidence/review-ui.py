"""Replay reviewer actions and record observed field values before/after a tab press."""
import json,os,shutil
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"))
    page=browser.new_page()
    page.goto("http://127.0.0.1:"+str(server.server_port))
    tab=page.locator('[data-case="compass"]')
    tab.click()
    page.locator('[value="D"]').check()
    page.select_option("#cite","F")
    page.locator('[type=submit]').click()
    previous=page.locator("#feedback").inner_text()
    tab.click()
    kept=[page.locator('[value="D"]').is_checked(),page.input_value("#cite"),page.locator("#feedback").inner_text()]
    page.locator('[value="D"]').check()
    page.select_option("#cite","F")
    page.locator('[type=submit]').click()
    page.locator('[value="U"]').check()
    updated=page.locator("#feedback").inner_text()
    print(json.dumps({"after_same_tab":kept,"initial_feedback":previous,"after_edit":updated},ensure_ascii=False))
    assert kept==[True,"F",previous] and previous and not updated
    page.locator('[type=submit]').click()
    page.locator('.next').click()
    page.locator('[value="D"]').check()
    page.select_option("#cite","P")
    page.select_option("#face","E−")
    page.locator('[type=submit]').click()
    for h,wanted in (("D","相容"),("U","排除"),("D","相容")):
        page.locator('[data-replay="'+h+'"]').click()
        detail=page.locator("#replayVerdict").inner_text()
        print(h,detail)
        assert wanted in detail

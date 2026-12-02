"""Verify that a player can send and read reports without scrolling away from the map."""
import argparse, functools, http.server, json, os, shutil, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--evidence',type=Path)
args=p.parse_args()
if args.evidence:args.evidence.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),args=['--no-sandbox'])
  for width,height in [(320,640),(360,740),(390,844)]:
    page=browser.new_page(viewport=dict(width=width,height=height),is_mobile=True,has_touch=True)
    page.goto(f'http://127.0.0.1:{server.server_port}')
    if args.evidence and width==360:page.screenshot(path=args.evidence/'onboarding.png')
    page.locator('#quickAsk').tap()
    expect(page.locator('#quickFeedback')).to_contain_text('5–6 步')
    expect(page.locator('#quickAsk')).to_be_disabled()
    assert page.locator('#quickAsk').evaluate("e=>getComputedStyle(e).borderStyle")=='dashed'
    assert page.evaluate('scrollY')==0
    assert page.locator('#mobileStation').bounding_box()['y']<height-44
    assert page.locator('#debrief').is_hidden() and not page.locator('.target').count()
    page.locator('#quickSetup').tap()
    page.locator('#mobileTide').select_option('1')
    page.locator('#applyQuick').tap()
    expect(page.locator('#quickFeedback')).to_contain_text('余 1 签')
    expect(page.locator('#quickAsk')).to_be_enabled()
    page.locator('#quickAsk').tap()
    expect(page.locator('#quickFeedback')).to_contain_text('9–10 步')
    expect(page.locator('#quickAsk')).to_contain_text('签已用尽')
    assert page.evaluate('scrollY')==0
    assert page.evaluate('innerWidth===document.documentElement.scrollWidth')
    if args.evidence and width==360:page.screenshot(path=args.evidence/'mobile-command.png')
    results.append(dict(width=width,height=height,scrollY=page.evaluate('scrollY'),visibleReceipt=page.locator('#quickFeedback').inner_text()))
    page.close()
  browser.close()
server.shutdown()
print(json.dumps(results,ensure_ascii=False,indent=2))

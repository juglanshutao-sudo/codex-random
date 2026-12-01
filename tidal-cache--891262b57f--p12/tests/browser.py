"""Exercise the rendered public UI in Chromium. Optional evidence destination."""
import argparse, functools, http.server, threading, shutil, tempfile, os, json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--evidence', type=Path)
args=p.parse_args()
if args.evidence: args.evidence.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
handler=functools.partial(Quiet,directory=str(root))
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
def shot(page,name):
    if args.evidence: page.screenshot(path=args.evidence/(name+'.png'),full_page=True)
def press(page,id): page.locator('#'+id).click()
def query(page,q):
    page.locator(f'[data-port="{q//3}"]').click()
    page.locator(f'[data-tide="{q%3}"]').click()
    press(page,'ask')
def choose(page,level,seed):
    press(page,'cases');page.locator('#chooselevel').select_option(str(level));page.locator('#seed').fill(str(seed));press(page,'start')
def dig(page,site):
    page.locator(f'[data-tile="{site}"]').click();press(page,'dig');press(page,'confirmDig')
def within(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'horizontal overflow'
errors=[]
results=[]
def open_page(ctx):
    page=ctx.new_page()
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url);page.locator('#cells button').first.wait_for()
    assert page.locator('#cells button').count()==36
    return page
with sync_playwright() as pw:
  executable=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or None
  with tempfile.TemporaryDirectory() as profile:
    desktop=pw.chromium.launch_persistent_context(profile,executable_path=executable,headless=True,viewport={'width':1200,'height':900},args=['--no-sandbox'])
    page=open_page(desktop)
    press(page,'rules');expect(page.locator('dialog')).to_be_visible();page.keyboard.press('Escape')
    page.locator('[data-tile="6"]').focus();page.keyboard.press('ArrowRight');expect(page.locator('[data-tile="7"]')).to_be_focused()
    page.locator('[data-tile="17"]').click();press(page,'mark');expect(page.locator('[data-tile="17"]')).to_have_class(__import__('re').compile('marked'));press(page,'mark')
    query(page,0);expect(page.locator('#ask')).to_be_disabled()
    expect(page.locator('#log')).to_contain_text('5–6 步')
    page.locator('#aid').check();page.locator('#log summary').click();within(page);shot(page,'desktop')
    desktop.close()
    desktop=pw.chromium.launch_persistent_context(profile,executable_path=executable,headless=True,viewport={'width':1200,'height':900},args=['--no-sandbox'])
    page=open_page(desktop);expect(page.locator('#log')).to_contain_text('5–6 步');expect(page.locator('#aid')).to_be_checked()
    expect(page.locator('[data-tile="17"]')).to_have_attribute('aria-current','true')
    query(page,1);expect(page.locator('#count')).to_contain_text('1 处');expect(page.locator('#ask')).to_be_disabled()
    press(page,'dig');press(page,'cancel');expect(page.locator('#debrief')).to_be_hidden()
    dig(page,17);expect(page.locator('#debrief')).to_contain_text('定位成功')
    page.locator('[data-replay="1"]').click();expect(page.locator('#reviewRoute')).to_contain_text('步')
    assert page.locator('.route').count()>=2
    page.reload();expect(page.locator('#debrief')).to_contain_text('定位成功')
    press(page,'again');expect(page.locator('#log')).to_contain_text('尚未收到报告')
    press(page,'cases');page.locator('#seed').fill('-2');press(page,'start');expect(page.locator('#invalid')).to_contain_text('整数')
    page.keyboard.press('Escape')
    choose(page,1,17);query(page,0);query(page,3);dig(page,25);expect(page.locator('#debrief')).to_contain_text('定位成功')
    results.extend(['desktop 1200x900','keyboard, marks & undo','close/relaunch persists query, selection, aid, ending','two proven wins, route, replay, invalid seed'])
    desktop.close()
  mobile=pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
  context=mobile.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
  p=open_page(context);choose(p,2,999999);query(p,1);p.locator('[data-tile="4"]').tap();p.locator('#aid').check()
  within(p);shot(p,'mobile');query(p,3);dig(p,4);expect(p.locator('#debrief')).to_contain_text('定位成功')
  choose(p,0,24);query(p,2);expect(p.locator('#log')).to_contain_text('不通')
  site=int(p.locator('.candidate:not([data-tile="17"])').first.get_attribute('data-tile'))
  dig(p,site);expect(p.locator('#debrief')).to_contain_text('错址');p.locator('[data-replay="2"]').click();expect(p.locator('#reviewRoute')).to_contain_text('阻断')
  press(p,'again');dig(p,17);expect(p.locator('#debrief')).to_contain_text('命中但证据不足')
  p.evaluate("localStorage.setItem('tidal-cache-p12-v1','{}')");p.reload();expect(p.locator('#hint')).to_contain_text('未能读取存档')
  results.extend(['mobile 390x844; touch tile and proven win','unreachable report, wrong dig and unproven dig','corrupt save recovery','0 horizontal overflow'])
  print(json.dumps({'chromium':mobile.version,'checks':results,'page_errors':errors},ensure_ascii=False,indent=2))
  mobile.close()
server.shutdown()
assert not errors

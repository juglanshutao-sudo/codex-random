"""Exercise the actual static app. Writes screenshots and a replay transcript."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from threading import Thread
import os,json,subprocess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def log_request(self,code='-',size='-'):
  responses.append((self.path,int(code)))
responses=[]
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=srv.serve_forever,daemon=True).start()
addr=f'http://127.0.0.1:{srv.server_port}/'
checks=[]
def ordinal_contrast(page):
 colors=page.locator('.clue.kept small').first.evaluate("""e=>[getComputedStyle(e).color,getComputedStyle(e.parentNode).backgroundColor]""")
 def lum(c):
  rgb=[int(v)/255 for v in c[4:-1].split(',')]
  linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
  return sum(v*w for v,w in zip(linear,[.2126,.7152,.0722]))
 light,dark=sorted([lum(c) for c in colors],reverse=True)
 ratio=(light+.05)/(dark+.05)
 assert ratio>=4.5,(colors,ratio)
 return {'colors':colors,'ratio':round(ratio,2)}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 pg=b.new_page(viewport={'width':1280,'height':820},device_scale_factor=1)
 errors=[]
 pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto(addr);pg.get_by_role('heading',name='Your hand').wait_for()
 assert pg.locator('.card:enabled').count()==2
 pg.screenshot(path=OUT/'desktop.png')
 pg.locator('button[data-action=rules]').click();assert pg.locator('#guide').evaluate('(e)=>e.open');pg.keyboard.press('Escape')
 pg.keyboard.press('1');assert pg.locator('.hero').inner_text().find('Tide 8')>=0
 pg.get_by_role('button',name='Undo').click();assert 'Flare 6' in pg.locator('.hero').inner_text()
 checks.append('Native guide modal, keyboard play, follow-suit guard, undo')
 pg.keyboard.press('2');pg.reload();assert 'Tide 8' in pg.locator('.hero').inner_text()
 for card in ['T2','T9','F1','R8']:pg.locator(f'[data-card="{card}"]').click()
 assert 'Contract met' in pg.locator('.hero').inner_text()
 official=pg.locator('.log').inner_text()
 pg.locator('[data-action=use-route]').click()
 for i in [2,3,4]:pg.locator(f'[data-toggle="{i}"]').click()
 assert 'Minimum reached' in pg.locator('.result').inner_text()
 pg.locator('[data-action=file]').click()
 assert 'Filed best: 2' in pg.locator('.result').inner_text()
 desktop_contrast=ordinal_contrast(pg)
 pg.evaluate('scrollTo(0,0)');pg.screenshot(path=OUT/'composer.png',full_page=True)
 pg.locator('[data-removed="0"]').click()
 for _ in range(5):pg.locator('[data-action=step]').press('Enter')
 witness=pg.locator('.log').inner_text()
 assert pg.locator('[data-action=step]').is_disabled()
 assert pg.locator('tbody tr').nth(0).locator('td').nth(2).inner_text().endswith('Open')
 pg.screenshot(path=OUT/'witness.png')
 pg.locator('[data-action=backstep]').click()
 assert pg.locator('.log li').count()==4
 pg.locator('[data-action=exit-replay]').click()
 pg.locator('[data-toggle="0"]').press('Enter')
 assert pg.locator('[data-action=file]').is_disabled()
 pg.locator('button.proof').filter(has_text='Alternative').click()
 assert pg.get_by_role('heading',name='Counterexample').is_visible()
 pg.locator('[data-action=exit-replay]').click();pg.locator('[data-action=draft]').click()
 for card in ['F1','T9','T2','R8','F8']:pg.locator(f'[data-card="{card}"]').click()
 custom=pg.locator('.clue strong').all_inner_texts()
 assert ''.join(custom)=='LWLLW'
 pg.reload();assert ''.join(pg.locator('.clue strong').all_inner_texts())=='LWLLW'
 # Transmit a non-official target between clean browser contexts.
 for i in [0,2,3]:pg.locator(f'[data-toggle="{i}"]').click()
 pg.locator('[data-action=share]').click()
 assert pg.locator('#ticket-code').input_value()=='ST1-NORTH-.W..W'
 pg.context.grant_permissions(['clipboard-read','clipboard-write'],origin=addr.rstrip('/'))
 pg.locator('#copy-code').click();pg.get_by_text('Ticket code copied.').wait_for()
 ticket_code=pg.evaluate('navigator.clipboard.readText()')
 pg.screenshot(path=OUT/'share.png')
 with pg.expect_download() as event:pg.locator('#proof-download').click()
 event.value.save_as(OUT/'sample-answer.json')
 verified=subprocess.run(['node','verify.mjs',str(OUT/'sample-answer.json')],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
 pg.keyboard.press('Escape')
 recipient=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 recipient.on('pageerror',lambda e:errors.append(str(e)))
 recipient.goto(addr)
 recipient.locator('[data-card="F8"]').tap() # existing station progress
 recipient.locator('[data-action=receive]').tap()
 for code,reason in [('ST1-NORTH-.....','multiple'),('ST1-NORTH-WWWWW','no legal')]:
  recipient.locator('#ticket-code').fill(code);recipient.locator('#receive-submit').tap()
  assert reason in recipient.locator('#exchange-status').inner_text()
 recipient.locator('#ticket-code').fill(ticket_code);recipient.locator('#ticket-code').press('Enter')
 assert recipient.locator('#station').input_value()=='received'
 assert 'OPEN RESULT' in recipient.locator('.hero-label').inner_text()
 recipient.locator('[data-card="F1"]').tap();recipient.reload()
 assert 'WIN REQUIRED' in recipient.locator('.hero-label').inner_text()
 recipient.screenshot(path=OUT/'received-mobile.png',full_page=True)
 for card in ['T9','T2','R8','F8']:recipient.locator(f'[data-card="{card}"]').tap()
 assert 'Contract met' in recipient.locator('.hero').inner_text()
 recipient.select_option('#station','north')
 assert 'Tide 8' in recipient.locator('.hero').inner_text()
 assert 'Solved' not in recipient.locator('.station-note').inner_text()
 recipient.close()
 checks+=['Clipboard exchange across isolated browser contexts, ambiguous and impossible codes rejected, custom play resumed after reload, original station progress preserved',verified]
 pg.locator('[data-action=preset]').click();assert 'Filed best: 2' in pg.locator('.result').inner_text()
 pg.locator('[data-action=play]').click();pg.locator('[data-action=restart]').click()
 for card in ['F1','T9','T2','R8','F8']:pg.locator(f'[data-card="{card}"]').click()
 assert pg.get_by_role('heading',name='Signal missed').is_visible()
 pg.select_option('#station','cape')
 assert pg.locator('.card').count()==7
 checks+=['Legal win/loss and custom routes, 5-step witness, unique and ambiguous masks, minimum record survives reload','Station switching and restart']
 mobile=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
 mobile.goto(addr);mobile.locator('.card').first.wait_for();mobile.screenshot(path=OUT/'mobile.png',full_page=True)
 assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
 mobile.locator('[data-card="F8"]').tap();assert 'Tide 8' in mobile.locator('.hero').inner_text()
 mobile.locator('[data-action=compose]').tap();mobile.locator('[data-toggle="2"]').tap()
 assert mobile.locator('[data-toggle="2"]').get_attribute('aria-pressed')=='false'
 mobile_contrast=ordinal_contrast(mobile)
 mobile.screenshot(path=OUT/'mobile-composer.png',full_page=True)
 for width in [320,360,768,1024]:
  mobile.set_viewport_size({'width':width,'height':800});assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
 checks+=['390 px touch play and compose, width guard at 320/360/768/1024 CSS pixels']
 pg.evaluate("localStorage.setItem('signal-tricks.coastal.v1','corrupt')");pg.reload()
 assert pg.locator('.card').count()==5
 assert not errors,errors
 checks+=['Corrupt save recovered, no uncaught browser errors']
 assert any(path=='/art/beacon.svg' and code==200 for path,code in responses),responses
 assert not any(code>=400 for _,code in responses),responses
 assert mobile.locator('.guide-icon path').count()==1
 b.close()
srv.shutdown()
(OUT/'visual-retest.json').write_text(json.dumps({'desktop_kept_ordinal':desktop_contrast,'mobile_kept_ordinal':mobile_contrast,'http_statuses':sorted(set(responses)),'guide':'Local inline vector path present'},indent=2)+'\n')
(OUT/'browser.json').write_text(json.dumps({'browser':'Chromium via Playwright','checks':checks,'solved_hand':official,'counterexample':witness,'custom_target':''.join(custom)},indent=2)+'\n')
print('\n'.join(checks))

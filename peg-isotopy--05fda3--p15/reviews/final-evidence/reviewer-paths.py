from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json,re
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
base=Path(__file__).parent
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=base)) as s,sync_playwright() as pw:
 Thread(target=s.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 print('Browser',b.version)
 def openp(n,size=(320,680)):
  p=b.new_page(viewport=dict(width=size[0],height=size[1]),has_touch=True)
  p.goto(f'http://127.0.0.1:{s.server_port}/p{n}/');print(n,'width',p.evaluate('[innerWidth,document.documentElement.scrollWidth]'));return p
 p=openp(11);p.locator('#volumes button').nth(2).click();p.locator('#solution').click()
 for _ in range(4):p.locator('#forward').click()
 print('P11 FRAME4',p.locator('#movieText').inner_text(),p.locator('#laws [aria-pressed=true]').inner_text(),p.locator('#preview').inner_text())
 p.locator('#laws button').nth(0).click()
 for _ in range(12):p.locator('#forward').click()
 print('P11 FRAME16',p.locator('#movieText').inner_text(),p.locator('#laws [aria-pressed=true]').inner_text(),p.locator('#preview').inner_text())
 p.locator('#laws button').nth(1).click();p.locator('#closeMovie').click()
 print('P11 close',p.locator('#count').inner_text(),p.locator('#laws [aria-pressed=true]').inner_text(),p.locator('#lawStatus').inner_text());p.close()
 p=openp(12);p.locator('#acts button').nth(2).click()
 def fold(i,k):
  p.locator('#joints button').nth(i).click();p.locator('#angles button').nth([-90,-45,0,45,90].index(k)).click()
 for i in (0,2,3):fold(i,-90)
 p.locator('#joints button').nth(1).click();p.locator('#hint').click();print('P12 before',p.locator('#moves').inner_text(),p.locator('#hintline').inner_text())
 line=p.locator('#hintline').inner_text();idx,ang=re.search(r'折 (\d+) 可调到 ([+-]?\d+)°',line).groups();fold(int(idx)-1,int(ang))
 p.locator('#guide').click();p.locator('#lampD').select_option('1600');p.locator('#wallS').select_option('400')
 print('P12 lamp',p.locator('#calPlots').inner_text().replace('\n',' '),'changed',p.locator('#moves').inner_text())
 with p.expect_download() as dl:p.locator('#trace').click()
 print('P12 trace',dl.value.suggested_filename);p.close()
 p=openp(13);p.locator('[data-file=shuttle]').click();p.locator('[data-choice=i]').click();p.locator('[data-act=rule]').click()
 p.locator('[data-root=gim]').click();p.locator('[data-root=kim]').click();p.locator('[data-act=roots]').click();p.locator('[data-witness="1"]').click()
 print('P13 early discriminate',p.locator('.task h3').inner_text(),p.locator('.used').inner_text())
 p.locator('[data-root=gim]').click();p.locator('[data-act=roots]').click();p.locator('#word').fill(' giM ');p.locator('#word').press('Enter');print('P13 sealed cards',p.locator('[data-evidence^=w]').count())
 p.locator('[data-evidence=r5]').click();p.locator('[data-evidence=w1]').click();p.locator('[data-act=certify]').click();print('P13 archived',p.locator('#progress').inner_text(),p.locator('.proof-receipt summary').inner_text());p.close()
 p=openp(14);p.locator('#route').select_option('2');p.locator('#original button').nth(2).click();p.locator('.cardA .freechar').first.click();p.locator('#check').click()
 print('P14 free rows',p.locator('.cardA .poem p').all_text_contents(),p.locator('#counter').inner_text())
 p.locator('#play').fill('0');p.locator('#prev').click();print('P14 min',p.locator('#counter').inner_text());p.locator('#play').fill('25');p.locator('#next').click();print('P14 max',p.locator('#counter').inner_text())
 print('P14 position',p.locator('#readingPosition').inner_text())
 with p.expect_download() as dl:p.locator('#save').click()
 print('P14 download',dl.value.suggested_filename);p.close()
 p=openp(15);err=[];p.on('pageerror',lambda e:err.append(str(e)));p.evaluate("localStorage.setItem('rope-repair-p15-v1', 'true')");p.reload();p.locator('#board').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Enter')
 print('P15 old save',p.locator('#steps').inner_text(),err)
 p.reload();print('P15 reloaded',p.locator('#steps').inner_text());p.close()
 b.close()

"""Play all cases via visible controls. Supply --url for an HTTP entry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser()
root=Path(__file__).resolve().parents[1]
parser.add_argument('--url')
parser.add_argument('--output',type=Path,default=root/'evidence')
args=parser.parse_args();args.output.mkdir(exist_ok=True,parents=True)
if not args.url:
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    args.url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
log=[]
def choose(p,cp,dp,leaf,donor=''):
    p.locator('#cp').select_option(cp);p.locator('#dp').select_option(dp)
    p.locator('#leaf').select_option(str(leaf))
    if leaf>=0:p.locator('#donor').select_option(donor)
    p.locator('#submit').click()
def inquire(page, device):
    page.locator('#investigate').click()
    assert page.locator('#probe-result').inner_text()==''
    # Filed A + borrow B lower vs B + borrow A upper: upper agrees, middle splits.
    page.locator('[data-leaf="0"]').click()
    assert '两案预测相同' in page.locator('#probe-result').inner_text()
    page.locator('[data-leaf="1"]').click()
    assert '可以分辨这两案' in page.locator('#probe-result').inner_text()
    page.locator('#receipt').select_option('B')
    assert '仍成立 2 案' in page.locator('#filtered').inner_text()
    page.get_by_role('button',name='回读乙本03 渡簿').click()
    assert page.locator('.word[data-w="B"][data-i="2"]').get_attribute('aria-pressed')=='true'
    page.locator('#back-to-sign').click()
    assert page.locator('[data-leaf="1"]').evaluate('(x)=>x===document.activeElement')
    page.locator('#receipt').select_option('C')
    assert '仍成立 1 案' in page.locator('#filtered').inner_text()
    page.locator('#receipt').select_option('B')
    page.locator('#inquiry').evaluate('(e)=>e.scrollIntoView({block:"start"})')
    if device:
        surface=page.locator('#inquiry') if device=='desktop' else page
        surface.screenshot(path=args.output/('v3-'+device+'-inquiry.webp'),type='webp',quality=91)
    page.locator('#rival').select_option('2')
    assert page.locator('#probe-result').inner_text()==''
    page.locator('[data-leaf="2"]').click()
    page.locator('#receipt').select_option('C')
    assert '推翻全部四案' in page.locator('#filtered').inner_text()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    p=b.new_page(viewport={'width':1340,'height':960},device_scale_factor=1)
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(args.url)
    assert p.get_by_role('heading',name='雨夜启闸').is_visible()
    assert p.locator('.word').count()==30
    p.locator('#rules-button').focus();p.keyboard.press('Enter')
    assert p.locator('dialog').is_visible();p.keyboard.press('Escape');assert not p.locator('dialog').is_visible()
    p.locator('#submit').click();assert p.locator('#cp').evaluate('(x)=>x===document.activeElement')
    choose(p,'B','A',-1)
    assert '退回' in p.locator('#verdict').inner_text()
    p.locator('.fault').first.click();assert p.locator('.word[aria-pressed=true]').evaluate('(x)=>x===document.activeElement')
    p.locator('[data-w="D"][data-i="2"].word').click();p.locator('#pin').click()
    assert '圈记 1' in p.locator('#evidence-count').inner_text()
    p.locator('#cp').select_option('A');p.locator('#dp').select_option('C');p.locator('#leaf').select_option('1')
    p.locator('#donor').select_option('B');p.evaluate('scrollTo(0,0)')
    p.screenshot(path=args.output/'desktop.webp',type='webp',quality=90)
    p.locator('#submit').click();assert '准予归档' in p.locator('#verdict').inner_text()
    log.append('第一卷：空提交定位父本；错树退回并跳至矛盾位点；圈记丁本 03；借中叶结案。')
    p.locator('#next').click();choose(p,'B','C',-1);assert '谱系相合' in p.locator('#verdict').inner_text()
    p.locator('#next').click();p.locator('[data-w="A"][data-i="0"].word').click()
    assert '各自改成同一读法' in p.locator('#reader').inner_text()
    choose(p,'A','C',0,'B');assert '谱系相合' in p.locator('#verdict').inner_text()
    log.append('第二卷直抄结案；第三卷点读甲乙独立同改的雾号，上叶借抄结案。')
    p.locator('#next').click()
    for dp,leaf,donor in [('A',2,'B'),('B',0,'A'),('B',0,'C'),('C',2,'B')]:
        choose(p,'A',dp,leaf,donor)
        assert '四解并存' in p.locator('#verdict').inner_text()
        p.locator('#verdict summary').click();assert p.locator('#verdict li').count()==3
        assert '四卷归架' in p.locator('#verdict').inner_text()
        if dp=='A':
            inquire(p,'desktop')
        p.locator('#retry').click()
        assert p.locator('#inquiry').is_hidden()
    p.reload();assert '4 / 4' in p.locator('#progress').inner_text()
    log.append('第四卷四种相容方案逐一交卷，三条替代假说、全馆终局及刷新保留 4/4 均通过。')
    for width in [390,320]:
        mobile=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.goto(args.url);mobile.locator('#case').select_option('2')
        mobile.locator('.word[data-w="B"][data-i="0"]').tap();mobile.locator('#pin').tap()
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if width==390:
            mobile.evaluate('scrollTo(0,0)');mobile.screenshot(path=args.output/'mobile.webp',type='webp',quality=90)
        mobile.get_by_role('link',name='写下假说').tap();choose(mobile,'A','C',0,'B')
        assert '准予归档' in mobile.locator('#verdict').inner_text()
        if width==390:
            mobile.locator('#proposal').scroll_into_view_if_needed()
            mobile.screenshot(path=args.output/'mobile-verdict.webp',type='webp',quality=88)
        mobile.locator('#case').select_option('0');choose(mobile,'A','C',1,'B')
        mobile.locator('#next').click();choose(mobile,'B','C',-1)
        mobile.locator('#next').click()
        assert mobile.locator('#investigate').count()==0
        choose(mobile,'A','A',2,'B')
        assert '四卷归架' in mobile.locator('#verdict').inner_text()
        inquire(mobile,'mobile' if width==390 else None)
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
        mobile.close()
    assert not errors,errors
    log.append('390 和 320 像素宽触屏点读、圈记、跳转、交卷成功，页面无横向溢出。')
    log.append('桌面、390 和 320 像素均已四卷归架；同预测、不同预测、来源回读与返回、改对照案清空、2/1/0 案反事实分组均通过。')
    b.close()
print(json.dumps({'actions':log,'browser_errors':errors},ensure_ascii=False,indent=2))

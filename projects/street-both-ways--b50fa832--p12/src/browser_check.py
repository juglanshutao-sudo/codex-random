"""Real offline Chromium paths; optional environment: CHROMIUM=/path/to/chrome."""
from pathlib import Path
import json,os,tempfile,threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def capture(page,tag):
    target=root/'evidence'/f'{tag}.webp'
    from io import BytesIO
    Image.open(BytesIO(page.screenshot(animations='disabled'))).convert('RGB').save(target,quality=86,method=6)
    print(f'{tag} {page.viewport_size} x-overflow',page.evaluate('document.documentElement.scrollWidth - innerWidth'))
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def click(p,a): p.locator(f'#reading [data-act="{a}"]').click()
with sync_playwright() as p, tempfile.TemporaryDirectory() as td:
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietFiles,directory=str(root)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=b.new_context(viewport={'width':1360,'height':880},accept_downloads=True)
    page=ctx.new_page()
    errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url);ctx.set_offline(True);page.evaluate('document.fonts.ready');capture(page,'desktop-cover')
    click(page,'D');page.keyboard.press('ArrowRight');click(page,'look')
    for _ in range(3):click(page,'walk')
    assert '第三把' in page.locator('.echo').inner_text()
    click(page,'look');capture(page,'desktop-receipt');before=page.locator('.reading').inner_text()
    ctx.set_offline(False);page.reload();ctx.set_offline(True);assert page.locator('.reading').inner_text()==before
    page.keyboard.press('ArrowLeft');assert '先认出她' in page.locator('.echo').inner_text()
    click(page,'turn');page.locator('#record').click()
    page.locator('[data-step="2"]').click();assert page.locator('.reading h1').inner_text()=='配匙摊'
    assert '已翻面' not in page.locator('.reading').inner_text()
    click(page,'next');assert '已翻面' in page.locator('.reading').inner_text()
    click(page,'resume')
    for _ in range(4):click(page,'walk')
    click(page,'post');click(page,'send-bill');assert '两笔分开' in page.locator('blockquote').inner_text()
    page.locator('#record').click()
    with page.expect_download() as info:page.locator('[data-act="export"]').click()
    file=Path(td)/'walk.json';info.value.save_as(file)
    print('exported actions',json.loads(file.read_text())['actions'])
    phone=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mob=phone.new_page();mob.on('pageerror',lambda err:errors.append(str(err)));mob.goto(url);phone.set_offline(True);capture(mob,'mobile-cover')
    click(mob,'M');click(mob,'walk');click(mob,'walk');click(mob,'look');click(mob,'walk');click(mob,'walk')
    assert '左挪半步' in mob.locator('.echo').inner_text()
    capture(mob,'mobile-receipt')
    for _ in range(4):click(mob,'walk')
    click(mob,'post');click(mob,'send-photo');assert '鞋底痒' in mob.locator('blockquote').inner_text()
    mob.locator('#book').click();mob.locator('#drawerBody details > summary').first.click()
    assert mob.locator('#drawerBody h3').first.is_visible();mob.locator('#close').click()
    mob.locator('#record').click()
    with mob.expect_file_chooser() as choose:mob.locator('[data-act="import"]').click()
    choose.value.set_files(file);mob.locator('#accept').click()
    assert '两笔分开' in mob.locator('blockquote').inner_text()
    phone.set_offline(False);mob.reload();phone.set_offline(True);assert '两笔分开' in mob.locator('blockquote').inner_text()
    mob.locator('#record').click()
    with mob.expect_file_chooser() as choose:mob.locator('[data-act="import"]').click()
    choose.value.set_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    mob.get_by_role('heading',name='脚印文件无效').wait_for();mob.locator('#close').click()
    assert '两笔分开' in mob.locator('blockquote').inner_text()
    plain=b.new_context(java_script_enabled=False);pp=plain.new_page();pp.goto(url)
    routes=pp.locator('.fallback > details')
    assert routes.count()==2
    routes.nth(1).locator(':scope > summary').click();end=routes.nth(1).locator('summary').filter(has_text='寄出蓝晒匙样');end.click()
    print('no-script details', routes.nth(1).get_attribute('open'), end.locator('..').get_attribute('open'), end.locator('..').inner_text())
    visible_line=end.locator('..').locator('p').first
    visible_line.wait_for(state='visible',timeout=5000)
    assert '给十七个人讲了怎么开锁' in visible_line.inner_text()
    assert errors==[],errors
    print('Local HTML served on loopback, offline interaction, both complete routes, arrows, inspection, remembered cross-voice echo, replay cursor boundaries, reload, JSON export/import across devices, invalid file preservation and no-JS ending: PASS.')
    b.close();server.shutdown();server.server_close()

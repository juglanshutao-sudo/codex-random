"""Browser integration and optional captures. Python Playwright + system Chromium."""
import argparse,json,os,shutil,subprocess,tempfile,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--evidence',type=Path,help='where to write PNGs and raw JSON')
opt=parser.parse_args(); out=opt.evidence
if out:out.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
report={'routes':[], 'screens':[], 'issues':[]}
def record(page,name):
    page.evaluate('document.fonts.ready')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if out:page.screenshot(path=str(out/(name+'.png')))
    report['screens'].append({'name':name,'width':page.viewport_size['width'],'height':page.viewport_size['height']})
def route(page,terms):
    for index,w in enumerate(terms):
        page.get_by_role('button',name='节末试选'+w).click()
        page.get_by_role('button',name='确认递词 →').click()
        page.get_by_role('button',name='读尾声 →' if index==2 else '下一节 →').click()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--disable-dev-shm-usage'])
    for n in range(8):
        code=f'{n:03b}';terms=[pair[int(bit)] for pair,bit in zip(['碗槽','铃绳','姓灯'],code)]
        ctx=browser.new_context(viewport={'width':1280,'height':800})
        pg=ctx.new_page();pg.on('pageerror',lambda err:report['issues'].append(str(err)))
        pg.goto(url)
        if n==0:
            record(pg,'desktop')
            assert pg.get_by_role('button',name='确认递词 →').is_disabled()
            pg.keyboard.press('Tab');assert pg.locator(':focus').inner_text()=='读法'
            pg.keyboard.press('Enter');assert pg.locator('dialog').is_visible()
            pg.keyboard.press('Escape')
        route(pg,terms);assert pg.get_by_role('heading',name='尾声',exact=True).is_visible()
        pg.reload();assert pg.get_by_role('heading',name='尾声',exact=True).is_visible()
        with pg.expect_download() as download:pg.get_by_role('button',name='下载全诗').click()
        text=Path(download.value.path()).read_text()
        assert text.rstrip()==(root/'evidence/v3/readings'/(code+'.txt')).read_text().rstrip()
        if n==0:
            pg.get_by_role('button',name='逐行对照').click()
            assert pg.locator('.rowdiff').count()==39
            pg.locator('#changes').check();assert pg.locator('.rowdiff').count()==13
            pg.locator('#word').select_option('碗');assert pg.locator('.rowdiff').count()==6
            record(pg,'comparison')
            pg.get_by_role('button',name='回到尾声').click()
            pg.get_by_role('button',name='从头演读').click()
            assert pg.get_by_role('button',name='← 上一句').is_disabled()
            for _ in range(38):pg.get_by_role('button',name='下一句 →').click()
            assert pg.get_by_role('button',name='收声 · 回到尾声').is_visible()
            pg.get_by_role('button',name='收声 · 回到尾声').click()
            pg.emulate_media(media='print');pg.evaluate("dispatchEvent(new Event('beforeprint'))")
            assert pg.locator('#print article p').count()==39
            pg.emulate_media(media='screen')
            pg.get_by_role('button',name='双人分角谱').click()
            assert pg.locator('#reader .score-row').count()==39
            pg.locator('#part').select_option('冰川')
            assert '起读' in pg.locator('#reader .score-row').first.inner_text()
            record(pg,'dual-score')
            pg.emulate_media(media='print');pg.evaluate("dispatchEvent(new Event('beforeprint'))")
            assert pg.locator('#print .score-sheet').count()==4
            assert pg.locator('#print .score-row').count()==78
            with tempfile.TemporaryDirectory() as td:
                pdf=(out/'dual-score-000.pdf') if out else Path(td)/'score.pdf'
                pg.pdf(path=str(pdf),format='A4',prefer_css_page_size=True)
                sheets=subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode().split('\f')
                sheets=[sheet for sheet in sheets if sheet.strip()]
                assert len(sheets)==4, len(sheets)
                assert all('分角谱' in sheet for sheet in sheets)
                assert '起读' in sheets[0]
                assert '接「灯」' in sheets[2]
                assert all('39' in sheets[k] for k in [1,3])
                report['pdf']={'pages':len(sheets),'role_lines':78,'cue_example':'接「灯」','size':pdf.stat().st_size}
            pg.emulate_media(media='screen')
        report['routes'].append({'code':code,'download':download.value.suggested_filename,'verse_lines':sum(x.startswith('〔') for x in text.splitlines())})
        ctx.close()
    ctx=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    pg=ctx.new_page();pg.goto(url);record(pg,'mobile')
    pg.get_by_role('button',name='试选碗',exact=True).tap()
    assert pg.get_by_role('heading',name='雪线以上').is_visible()
    pg.get_by_role('button',name='节末试选槽').tap()
    assert pg.get_by_role('button',name='试选槽',exact=True).get_attribute('aria-pressed')=='true'
    record(pg,'mobile-preview')
    pg.get_by_role('button',name='确认递词 →').tap();pg.reload()
    assert pg.get_by_text('我从一排乳齿下经过，羊倌添满了',exact=False).is_visible()
    record(pg,'mobile-river')
    pg.get_by_role('button',name='← 上一节').tap();pg.get_by_role('button',name='试选碗',exact=True).tap();pg.get_by_role('button',name='确认递词 →').tap()
    assert pg.get_by_text('我进了寡婆的灶间',exact=False).is_visible()
    pg.evaluate("localStorage.setItem('glacier-sestina.reading.v1','{broken')");pg.reload()
    assert pg.get_by_role('button',name='试选碗',exact=True).is_visible()
    browser.close()
server.shutdown()
assert not report['issues']
report['checks']=['desktop keyboard: help + escape','8 full routes via UI + reload + real UTF-8 download','39-line full compare → 13 changed → 6 containing 碗','manual performance 1–39','two distinct actor sheets, 78 actor slots, four printed PDF pages verified through pdftotext','print layout has 39 labelled verses','inline preview stays on stanza and can change at end; separate confirmation','touch + reload + first-decision revision','corrupt-save recovery','no horizontal overflow at captured states']
result=json.dumps(report,ensure_ascii=False,indent=2)
if out:(out/'browser.json').write_text(result+'\n')
print(result)

"""Print the plates, exercise both dossiers, and capture the observed browser states."""
import json, os, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
demo=root/'demo'/'V3'
demo.mkdir(exist_ok=True)
checks=[]
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:"+str(server.server_port)+"/"
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),headless=True)
    p=browser.new_page()
    p.goto(url+'print.html')
    p.evaluate("document.fonts.ready")
    assert p.locator('.page').count()==6
    p.pdf(path=demo/'dossier.pdf',prefer_css_page_size=True,print_background=True,display_header_footer=False)
    p.close()
    for label,w,h,touch in [('desktop',1440,900,False),('touch',390,844,True)]:
        page=browser.new_page(viewport={'width':w,'height':h},has_touch=touch,is_mobile=touch,reduced_motion='reduce')
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url+'index.html')
        page.evaluate("document.fonts.ready")
        for name,seq,cite1,cite2,face in [('harbour',['LR','RL'],'H','A','R−'),('compass',['D','U'],'F','P','E−')]:
            page.locator('[data-case="'+name+'"]').click()
            assert page.locator('#face').count()==0
            page.locator('input[value="'+seq[0]+'"]').check()
            page.select_option('#cite',cite1)
            page.locator('[type=submit]').click()
            assert '另有折史' in page.locator('#feedback').inner_text()
            page.locator('input[value="'+seq[1]+'"]').check()
            if name=='harbour':
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=demo/(label+'.png'),full_page=touch)
            page.locator('[type=submit]').click()
            assert '两种折法' in page.locator('#feedback').inner_text()
            page.locator('.next').click()
            page.locator('input[value="'+seq[1]+'"]').check()
            page.select_option('#cite',cite2)
            page.locator('[type=submit]').click()
            assert '该折法得到' in page.locator('#feedback').inner_text()
            page.locator('input[value="'+seq[1]+'"]').uncheck()
            page.locator('input[value="'+seq[0]+'"]').check()
            page.select_option('#face',face)
            page.locator('[type=submit]').click()
            assert '结案' in page.locator('#feedback').inner_text()
            assert page.locator('.step').count()==len(seq[0])+1
            page.locator('[data-replay="'+seq[1]+'"]').click()
            assert '完全展开' in page.locator('#steps').inner_text()
            if name=='compass' and label=='desktop':
                page.screenshot(path=demo/'reconstruction.png',full_page=True)
            page.reload()
            page.locator('[data-case="'+name+'"]').click()
            assert '结案' in page.locator('#feedback').inner_text()
            page.locator('#reset').click()
            assert page.locator('#ballot').is_visible()
            assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
            checks.append(dict(viewport=label,case=name,checks='underclaim, ambiguity, rejected counterexample, cited solution, alternate reconstruction, reload and reset'))

        page.locator('a[href="lock.html"]').click()
        for history,direction,expected in [('LR','E','○'),('LR','W','△'),('RL','E','△'),('RL','W','○')]:
            page.select_option('#history',history)
            page.select_option('#direction',direction)
            assert ('开窗可读 '+expected) in page.locator('#trial').inner_text()
        page.locator('[value="LRW"]').check()
        page.locator('#lockForm button').click()
        assert '物证 K' in page.locator('#result').inner_text()
        page.locator('[value="LRW"]').uncheck()
        page.locator('[value="LRE"]').check()
        page.locator('[value="RLW"]').check()
        page.locator('#lockForm button').click()
        page.click('#open')
        page.locator('[value="LRE"]').check()
        page.locator('#lockForm button').click()
        assert '物证 T' in page.locator('#result').inner_text()
        page.locator('[value="LRE"]').uncheck()
        page.locator('[value="RLW"]').check()
        page.locator('#lockForm button').click()
        assert '结案' in page.locator('#result').inner_text()
        page.screenshot(path=demo/('lock-'+label+'.png'),full_page=True)
        with page.expect_download() as download:
            page.locator('header a').click()
        assert download.value.suggested_filename=='dossier.pdf'
        assert download.value.path().read_bytes()==(demo/'dossier.pdf').read_bytes()
        page.select_option('#direction','E')
        assert '与物证 K 冲突' in page.locator('#trial').inner_text()
        page.reload()
        assert '符合已开物证' in page.locator('#trial').inner_text()
        assert '结案' in page.locator('#result').inner_text()
        page.click('#restart')
        assert page.locator('#lockForm').is_visible() and '1 / 2' in page.locator('#level').inner_text()
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        checks.append(dict(viewport=label,case='paper lock',checks='four routings, two distinct rejection traces, both verdicts, download equality, reload and reset'))
        assert not errors,errors
        page.close()
    browser.close()
(root/'evidence'/'V3'/'browser.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(checks)

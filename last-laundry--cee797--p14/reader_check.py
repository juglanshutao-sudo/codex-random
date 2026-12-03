from pathlib import Path
import json
import subprocess
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent
evidence=root/'evidence'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
url=base+'/edition/reader.html'
result=[]
readme_content=subprocess.check_output(['pandoc','--from=gfm','--to=html5','README.md'],cwd=root).decode()
readme_html='<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{font:17px/1.6 sans-serif;max-width:48rem;margin:auto;padding:1rem}a{color:#75402e}</style>'+readme_content
with sync_playwright() as runtime:
    b=runtime.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for name,w,h in [('desktop',1280,880),('phone',390,844),('narrow',320,680)]:
        s=b.new_page(viewport={'width':w,'height':h})
        s.goto(url)
        s.evaluate('document.fonts.ready')
        assert s.locator('article').count()==3
        assert s.locator('details[open]').count()==0
        s.screenshot(path=str(evidence/'blind'/f'{name}-reading.png'))
        s.get_by_role('navigation').get_by_text('鱼尾').click()
        s.locator('#p2 summary').focus()
        s.keyboard.press('Enter')
        assert s.locator('#p2 details').get_attribute('open') is not None
        s.locator('#p2 details').scroll_into_view_if_needed()
        s.screenshot(path=str(evidence/'blind'/f'{name}-verso.png'))
        assert s.locator('#p2 details').inner_text().count('这头你拿着。')==2
        metrics=s.evaluate('''() => ({viewport:innerWidth, document_width:document.documentElement.scrollWidth, visible_versos:document.querySelectorAll("details[open]").length, poem_lines_per_stanza:[...document.querySelectorAll(".stanza")].map(p=>Math.round(p.getBoundingClientRect().height/parseFloat(getComputedStyle(p).lineHeight)))})''')
        assert metrics['document_width']==w
        assert set(metrics['poem_lines_per_stanza'])=={4},metrics
        # README 使用实际的 GFM 转换结果，首屏至折叠区域均检查可见文字。
        home=base+'/readme.html'
        s.route(home,lambda route:route.fulfill(content_type='text/html; charset=utf-8',body=readme_html))
        s.goto(home)
        assert s.locator('details[open]').count()==0
        for spoiler in ('徒弟系上师傅的围裙','母亲沿着鱼尾把布推回去','带木夹的半截绳上'):
            assert spoiler not in s.locator('body').inner_text()
        s.screenshot(path=str(evidence/'blind'/f'{name}-entry.png'))
        s.get_by_role('link',name='打开网页读本').click()
        assert s.url==url
        assert s.locator('details[open]').count()==0
        s.locator('#p3 summary').click()
        last=s.locator('#p3 details').inner_text()
        assert '徒弟的衣袋' in last and '两只口袋' not in last
        s.get_by_role('link',name='双人排练本').click()
        assert s.url.endswith('/edition/rehearsal.html')
        assert s.locator('#both').is_checked()
        score_cases=[]
        s.locator('#focus-a').focus()
        s.keyboard.press('Space')
        for part in ('a','b'):
            s.locator('#focus-'+part).check()
            assert s.locator('#focus-'+part).is_checked()
            score=s.evaluate("""() => ({width:document.documentElement.scrollWidth,
                rows:[...document.querySelectorAll('.score-row')].map(row=>({
                  role:row.dataset.part, edge:getComputedStyle(row).borderLeftColor,
                  height:Math.round(row.querySelector('.verse').getBoundingClientRect().height/parseFloat(getComputedStyle(row).lineHeight))
                }))})""")
            assert len(score['rows'])==48 and score['width']==w
            assert all(row['height']==1 for row in score['rows'])
            assert all((row['edge']=='rgb(129, 60, 41)')==(row['role']==part) for row in score['rows'])
            score_cases.append(dict(part=part,highlighted=sum(row['role']==part for row in score['rows'])))
        s.get_by_role('navigation').get_by_text('鱼尾').click()
        s.screenshot(path=str(evidence/'blind'/f'{name}-score.png'))
        s.locator('#both').check()
        assert all(color=='rgba(0, 0, 0, 0)' for color in s.locator('.score-row').evaluate_all('(rows)=>rows.map(r=>getComputedStyle(r).borderLeftColor)'))
        for txt,tail in [('打印三页双人谱 PDF','rehearsal.pdf'),('回到诗册','reader.html')]:
            href=s.get_by_role('link',name=txt,exact=True).get_attribute('href')
            assert href==tail and s.request.get(base+'/edition/'+href).status==200
        result.append(dict(device=name,**metrics,score_cases=score_cases,score_rows=48,score_rows_wrapped=0,readme_entry_to_poem=True))
        s.close()
    print(b.version)
    b.close()
server.shutdown()
(evidence/'reader-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')

"""Browser regression for a move with fixed corners and opposing partition choices."""
import json, runpy
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
url=runpy.run_path(str(root/'review-probe.py'))['open_server']()
summary=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name,w,h in [('desktop',1360,900),('mobile',390,844)]:
        for mask,side,dest,winner in [(0,'outside','面 01','乙'),(1,'inside','面 03','甲')]:
            page=browser.new_page(viewport={'width':w,'height':h},has_touch=w<500,is_mobile=w<500,device_scale_factor=1)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url)
            def click(selector):
                target=page.locator(selector)
                (target.tap if w<500 else target.click)()
            for i in (1,2):click(f'#paper [data-c="0"][data-i="{i}"]')
            if mask:click('#partition input')
            assert dest in page.locator('#paper').inner_text()
            assert '孤芽 A' in page.locator('#effect .side').filter(has_text=dest).inner_text()
            click('#commit')
            for action in ['#prev','#next']:click(action)
            label=page.locator('#history .active').inner_text()
            expected='孤芽 A '+('进入' if mask else '留在')+dest
            assert expected in label and 'D·2—C·3' in label and expected in page.locator('#stepDetail').inner_text()
            assert dest in page.locator('#boardTitle').inner_text()
            page.reload();assert expected in page.locator('#stepDetail').inner_text()
            click('#studyOpen')
            assert winner+'方可胜'==page.locator('.lineCard h3').first.inner_text()
            if name=='desktop' and mask==1:page.screenshot(path=str(root/'evidence/v3-comparison.png'))
            click('.lineCard:first-child button')
            assert page.locator('#cursor').inner_text().startswith('3 / ')
            page.screenshot(path=str(root/f'evidence/v3-{name}-{side}.png'),full_page=True)
            # Exported external sample and in-game full study must be the very same book.
            click('#exchange')
            book=json.loads(page.locator('#notation').input_value())
            assert book==json.loads((root/f'demos/divide-{side}.json').read_text())
            page.locator('#load').click()
            assert page.locator('#turn').inner_text()==winner+'方获胜'
            while page.locator('#cursor').inner_text().split()[0]!='2':click('#prev')
            click('#next');assert expected in page.locator('#stepDetail').inner_text()
            assert dest in page.locator('#boardTitle').inner_text()
            while page.locator('#next').is_enabled():click('#next')
            assert page.locator('#turn').inner_text()==winner+'方获胜'
            click('#inspectEnd')
            counts=list(map(int,page.locator('.audit tbody tr td:last-child').all_inner_texts()))
            assert max(counts)<=1
            assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
            assert not errors,errors
            summary.append(dict(viewport=[w,h],mask=mask,recordLabel=label,firstReplayFace=dest,winner=winner,finish=len(book['moves']),terminalFaceLives=counts,errors=errors))
            page.goto(url+'?study='+side)
            assert page.locator('#cursor').inner_text()==f"3 / {len(book['moves'])}"
            click('#next');page.reload()
            assert page.locator('#cursor').inner_text()==f"4 / {len(book['moves'])}"
            if name=='desktop' and mask==1:
                click('#library');click('[data-p=corner]')
                click('#paper [data-c="0"][data-i="6"]')
                assert page.locator('#paper [data-c="0"][data-i="8"]').count()==0
                assert '共用余命' in page.locator('#effect').inner_text()
            page.close()
    browser.close()
print(json.dumps(summary,ensure_ascii=False,indent=2))

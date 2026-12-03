"""Play two unseen deals using only browser-visible public groupings."""
from review import server, deal, ROOT, check
from playwright.sync_api import sync_playwright
from pathlib import Path
import json

def attempt(page, seed, tag):
    deal(page,seed)
    trial=0
    page.click('#plan')
    assert page.locator('#run-probe').is_disabled()
    page.select_option('#probe','0')
    page.keyboard.press('Escape')
    assert page.locator('#trials').inner_text()=='6'
    while True:
        page.click('#plan')
        candidates=page.locator('#hyp-a option').all_text_contents()
        if len(candidates)<2:
            winner=page.locator('#modal p').nth(1).inner_text().split('「')[1].split('」')[0]
            page.keyboard.press('Escape')
            break
        def forecast(card):
            page.select_option('#probe',str(card))
            return [p.inner_text().split('、') if p.inner_text()!='无' else [] for p in page.locator('.splitgroups p').all()]
        # The test player reads the hypothetical outcomes, independent of the hidden target.
        scores=[min(map(len,forecast(card))) for card in range(9)]
        card=scores.index(max(scores))
        passed,rejected=forecast(card)
        page.select_option('#hyp-a',label=passed[0])
        page.select_option('#hyp-b',label=rejected[0])
        assert '这张牌能区分甲、乙' in page.locator('#forecast').inner_text()
        if trial==0:
            page.screenshot(path=ROOT/'evidence'/f'v3-{tag}-comparison.png')
        print(tag, seed, 'candidate rules:',candidates,'card:',card,'if accepted:',passed,'if rejected:',rejected)
        page.click('#run-probe');trial+=1
        print('actual:',page.locator('#message').inner_text())
        assert int(page.locator('#trials').inner_text())==6-trial
        if trial==1:
            page.screenshot(path=ROOT/'evidence'/f'v3-{tag}.png',full_page=True)
            page.click('#journal')
            page.get_by_text('试出前的预测分组',exact=True).click()
            assert '当时比较了 '+passed[0]+'、'+rejected[0] in page.locator('#modal').inner_text()
            page.click('#prev')
            assert '试出前的预测分组' not in page.locator('#modal').inner_text()
            page.click('#close')
            page.reload()
        assert trial<=5
    page.select_option('#rule',label=winner)
    page.click('#claim');assert not page.locator('#known-conflict').count()
    page.click('#confirm')
    assert page.get_by_role('heading',name='规则已破译').is_visible()
    assert '证据已唯一锁定' in page.locator('#modal').inner_text()
    print(tag,'completed with',trial,'trials, rule',winner)
    page.click('#close')
    assert page.locator('#plan').is_disabled()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')

if __name__=='__main__':
    s=server()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for tag,w,h,seed in [('desktop',1360,850,917311),('mobile',375,812,832607)]:
            page=b.new_page(viewport={'width':w,'height':h},is_mobile=tag=='mobile',has_touch=tag=='mobile')
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{s.server_port}/')
            attempt(page,seed,tag)
            check(page)
            assert not errors,errors
            page.close()
        b.close()
    s.shutdown()

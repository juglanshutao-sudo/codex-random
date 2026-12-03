"""Operate the same buttons as a player. Produce a portable, replayable full-deal record."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "v3"
OUT.mkdir(exist_ok=True)
def readface(button):
    return int(button.locator(".rank").inner_text())
def set_choices(cards, value):
    singles=[[i] for i,c in enumerate(cards) if c==value]
    if singles:
        return singles
    import itertools
    return [list(g) for k in range(2,len(cards)+1)
            for g in itertools.combinations(range(len(cards)),k) if sum(cards[i] for i in g)==value] or [[]]
def pick(page):
    hands=page.locator('#hand button').all()
    table=page.locator('#table button').all()
    ranks=[readface(c) for c in table]
    choices=[]
    for i,b in enumerate(hands):
        for group in set_choices(ranks,readface(b)):
            rewards = ([b]+[table[j] for j in group]) if group else []
            names=[c.get_attribute("aria-label") for c in rewards]
            value=len(names)+sum(2 for n in names if n.startswith("金币"))+18*("金币7" in names)+10*(bool(group) and len(group)==len(ranks))
            choices.append((value,i,group))
    _,i,group=max(choices)
    hands[i].click()
    for j in group: table[j].click()
    page.locator('#commit').click()
def solution(page,hand,cards):
    page.locator('#hand').get_by_role('button',name=hand,exact=True).click()
    for c in cards:page.locator('#table').get_by_role('button',name=c,exact=True).click()
    page.locator('#commit').click()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={"width":1320,"height":900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.screenshot(path=OUT/'desktop.png',full_page=True)
    for i,(card,take) in enumerate([("木桨7",["酒杯3","宝剑4"]),("酒杯8",["金币7","宝剑1"]),("木桨8",[])]):
        page.locator('#lessons button').nth(i).click()
        solution(page,card,take)
        assert page.locator('#hint').inner_text().startswith("达成目标。")
        page.get_by_role('button',name="返回整局",exact=True).click()
    for _ in range(18):pick(page)
    assert '本副结算' in page.locator('#dlgTitle').inner_text()
    page.screenshot(path=OUT/'settlement.png',full_page=True)
    result=page.locator('#body').inner_text()
    print(result)
    with page.expect_download() as box:page.get_by_role('button',name="导出棋谱",exact=True).click()
    box.value.save_as(OUT/'full-deal.json')
    page.locator('#close').click()
    page.locator('#files').click()
    page.locator('input[type=file]').set_input_files(OUT/'full-deal.json')
    expect(page.locator('#phase')).to_contain_text('0 / 36')
    for i in range(36):page.locator('#commit').click()
    assert '36 / 36' in page.locator('#phase').inner_text()
    page.locator('#detail').click()
    assert result==page.locator('#body').inner_text()
    page.locator('#close').click()
    page.locator('#commit').click()
    page.locator('#new').click()
    page.locator('input[type=text]').fill('PORTO-2800')
    page.get_by_role('button',name='发牌',exact=True).click()
    page.locator('#hand button').first.focus()
    page.keyboard.press('Space')
    assert page.locator('#hand button').first.get_attribute('aria-pressed')=='true'
    page.locator('#table').get_by_role('button',name='金币7').focus()
    page.keyboard.press('Enter')
    assert page.locator('#commit').is_enabled()
    mobile=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,reduced_motion="reduce")
    mobile.goto(url)
    mobile.locator('#hand button').first.tap()
    mobile.locator('#table').get_by_role('button',name='金币7').tap()
    mobile.screenshot(path=OUT/'mobile.png',full_page=True)
    mobile.locator('#commit').tap()
    assert '金币7' in mobile.locator('#history').inner_text()
    assert mobile.evaluate('document.documentElement.scrollWidth===window.innerWidth')
    assert not errors,errors
    print("Desktop: 3 puzzles, 18 player turns, 18 computer replies, exported and imported JSON, 36-step replay with identical scoring, keyboard selection: PASS")
    print("390px mobile touch: hand, coin seven, confirm, history and viewport width: PASS")
    browser.close()

server.shutdown()

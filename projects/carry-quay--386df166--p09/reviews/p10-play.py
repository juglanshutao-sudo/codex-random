"""P10 independent UI replay. Run from this project directory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path('tests').resolve()))
from browser_host import host
from playwright.sync_api import sync_playwright,expect
with host() as host_url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':320,'height':700})
    page.goto(host_url)
    loc=page.locator
    def start(mode,opening):
        loc('#newGame').click(); loc('#mode').select_option(mode);loc('#opening').select_option(str(opening));loc('#start').click()
    def move(w,seal=-1):
        loc(f'[data-wheel="{w}"]').click()
        if seal>=0: loc('#seal').select_option(str(seal))
        loc('#commit').click()
    start('local',2);move(2,0)
    expect(loc('[data-wheel="0"]')).to_be_disabled()
    page.reload(); expect(loc('[data-wheel="0"]')).to_be_disabled()
    move(1);expect(loc('[data-wheel="0"]')).to_be_enabled()
    move(0)
    expect(loc('#preview')).to_contain_text('获胜');expect(loc('#count')).to_contain_text('03')
    print('local C 封A → B → A',loc('#preview').inner_text(),loc('#journal').inner_text().replace('\n',' / '))
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('320px终局整页无横溢出。日志是否滚动',loc('#journal').evaluate('e=>[e.clientHeight,e.scrollHeight,getComputedStyle(e).overflowY]'))
    start('cpu',0);move(1);loc('#rules').click();page.wait_for_timeout(1000)
    expect(loc('#count')).to_contain_text('01');loc('#gotIt').click();page.reload()
    expect(loc('#count')).to_contain_text('02');print('CPU暂停后刷新只走一手',loc('#journal').inner_text().replace('\n',' / '))
    while '已清仓' not in loc('#turn').inner_text():
        if loc('#commit').is_enabled():loc('.wheel:enabled').last.click();loc('#commit').click()
        page.wait_for_timeout(900)
    print('CPU对局',loc('#preview').inner_text(),loc('#count').inner_text())
    start('local',1);expect(loc('#count')).to_contain_text('00');expect(loc('#scores')).to_contain_text('封签 1 张')
    print('再次换局，不继承上局分数、禁轮、回合记录。')
    browser.close()

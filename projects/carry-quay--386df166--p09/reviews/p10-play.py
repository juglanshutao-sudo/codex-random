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
    if '--v3' in sys.argv:
        expect(loc('#sealControl')).to_be_hidden()
        expect(loc('#preview')).to_contain_text('A 轮 → B 轮 → C 轮')
        before=page.evaluate('localStorage.getItem("carry-quay-v1")')
        loc('#analyse').click()
        loc('#reviewStep').select_option('0')
        expect(loc('#reviewBefore')).to_contain_text('少争取 5 分')
        for wanted,total in [('转 C 轮，封 C 轮','3 ∶ 1'),('转 C 轮，保留封签','0 ∶ 3')]:
            option=loc('#candidate option').filter(has_text=wanted).first
            loc('#candidate').select_option(option.get_attribute('value'))
            expect(loc('#forecast')).to_contain_text(total)
            loc('#forecast summary').click()
            print('首手备选',wanted,loc('#forecast').inner_text().replace(chr(10),' '))
        loc('#reviewStep').select_option('2')
        expect(loc('#reviewBefore')).to_contain_text('手前轮值 1 · 2 · 2')
        loc('#gotIt').click()
        assert page.evaluate('localStorage.getItem("carry-quay-v1")')==before
    start('cpu',0);move(1);loc('#rules').click();page.wait_for_timeout(1000)
    expect(loc('#count')).to_contain_text('01');loc('#gotIt').click();page.reload()
    expect(loc('#count')).to_contain_text('02');print('CPU暂停后刷新只走一手',loc('#journal').inner_text().replace('\n',' / '))
    while '已清仓' not in loc('#turn').inner_text():
        if loc('#commit').is_enabled():loc('.wheel:enabled').last.click();loc('#commit').click()
        page.wait_for_timeout(900)
    print('CPU对局',loc('#preview').inner_text(),loc('#count').inner_text())
    start('local',1);expect(loc('#count')).to_contain_text('00');expect(loc('#scores')).to_contain_text('封签 1 张')
    print('再次换局，不继承上局分数、禁轮、回合记录。')
    if '--v3' in sys.argv:
        page.evaluate("localStorage.setItem('carry-quay-v1',JSON.stringify({opening:2,mode:'local',moves:[[2,0],[0,-1]]}))")
        page.reload();expect(loc('#storage')).to_contain_text('旧进度无法复现');expect(loc('#count')).to_contain_text('00')
        print('伪造第二手从禁轮起动，拒绝回放并恢复空记录。')
        blocked=browser.new_context();blocked.add_init_script("Storage.prototype.setItem=()=>{throw Error('blocked')}; Storage.prototype.getItem=()=>{throw Error('blocked')}")
        qp=blocked.new_page();qp.goto(host_url)
        expect(qp.locator('#storage')).to_contain_text('无法读取')
        qp.locator('#commit').click();expect(qp.locator('#storage')).to_contain_text('无法保存')
        expect(qp.locator('#count')).to_contain_text('02')
        print('不可读写存储时报告读/写失败，人机对战仍能继续。')
    browser.close()

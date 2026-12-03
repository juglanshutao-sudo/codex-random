"""Play the reviewed position and compare alternate trajectories in Chromium."""
from pathlib import Path
from io import BytesIO
import json
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_host import host

out=Path(__file__).resolve().parents[1]/'evidence'
with host() as url,sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    reports={}
    frames=[]
    for label,w,h in [('desktop',1280,840),('narrow',390,844),('small',320,700)]:
        ctx=browser.new_context(viewport={'width':w,'height':h},reduced_motion='reduce')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate('document.fonts.ready')
        def photo(suffix):
            if label!='small':
                page.screenshot(path=out/f'v3-{label}{suffix}.png',full_page=True)
        def frame():
            if label=='desktop':
                im=Image.open(BytesIO(page.screenshot())).convert('RGB')
                im.thumbnail((800,525))
                frames.append(im)
        def move(wheel,lock=None):
            page.locator(f'[data-wheel="{wheel}"]').click()
            if lock is not None:
                page.locator('#seal').select_option(str(lock))
            frame()
            page.locator('#commit').click()
        def has(t):
            return t in page.locator('body').inner_text()
        photo('')
        page.locator('#newGame').click()
        page.locator('#mode').select_option('local')
        page.locator('#opening').select_option('2')
        page.locator('#start').click()
        move(2,0)
        assert page.locator('[data-wheel="0"]').is_disabled()
        page.reload()
        assert page.locator('[data-wheel="0"]').is_disabled()
        move(1)
        assert page.locator('[data-wheel="0"]').is_enabled()
        move(0)
        frame();photo('-end')
        assert has('6 ∶ 0') and has('A 轮 → B 轮 → C 轮')
        assert page.locator('#sealControl').is_hidden()
        history=page.locator('#journal').inner_text()
        page.locator('#analyse').click()
        page.locator('#reviewStep').select_option('0')
        assert has('少争取 5 分') and has('行动方多得 2 分')
        select=page.locator('#candidate')
        choice=next(t for t in select.locator('option').all_text_contents() if t.startswith('转 C 轮，保留封签'))
        select.select_option(label=choice)
        assert has('行动方少得 3 分') and has('0 ∶ 3')
        page.locator('#forecast summary').click()
        assert has('青方转 C（+3）')
        photo('-review');frame()
        page.keyboard.press('Escape')
        assert page.locator('dialog').is_hidden() and page.locator('#journal').inner_text()==history
        page.reload()
        assert page.locator('#analyse').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.locator('#commit').click()
        page.locator('#opening').select_option('0')
        page.locator('#mode').select_option('cpu')
        page.locator('#start').click()
        move(1)
        page.locator('#rules').click()
        page.wait_for_timeout(1000)
        assert page.locator('.entry').count()==1
        page.locator('#gotIt').click()
        page.reload()
        page.wait_for_timeout(1100)
        assert page.locator('.entry').count()==2
        while '已清仓' not in page.locator('#turn').inner_text():
            if page.locator('#commit').is_enabled():
                page.locator('.wheel:enabled').last.click()
                page.locator('#commit').click()
            page.wait_for_timeout(920)
        reports[label]={'local':'6:0 triple carry','cpu':page.locator('#preview').inner_text(),'alternative_values':[2,-3],'pause_and_reload_one_cpu_reply':True,'errors':errors}
        assert not errors
        for turns in [[[0,2],[2,-1]],[[]]]:
            page.evaluate("(moves)=>localStorage.setItem('carry-quay-v1',JSON.stringify({opening:0,mode:'cpu',moves}))",turns)
            page.reload()
            assert has('旧进度无法复现') and page.locator('.entry').count()==0
        ctx.close()
    ctx=browser.new_context()
    ctx.add_init_script("Storage.prototype.setItem=()=>{throw new Error('quota')}")
    page=ctx.new_page()
    page.goto(url)
    page.locator('#commit').click()
    assert page.locator('#storage').inner_text()=='本机无法保存进度'
    print(json.dumps({'browser':browser.version,'viewports':reports,'invalid_saved_move_rejected':True,'malformed_tuple_rejected':True,'storage_failure_reported':True},ensure_ascii=False,indent=2))
    browser.close()
    frames[0].save(out/'demo.gif',save_all=True,append_images=frames[1:5],duration=1800,loop=0,optimize=True)

"""Regression reproductions for the independent review. Run with an HTTP-capable sandbox."""
import os
from playwright.sync_api import expect, sync_playwright
from browser import serving, swipe, keys, shot, check_layout

def plot(page,name):
    page.get_by_role('button',name='Plot atlas',exact=True).click()
    page.get_by_role('button',name=name,exact=False).click()

def play(page,route):
    for direction in route: page.keyboard.press(keys[direction])

def stale_pages(browser,url):
    for order in (0,1):
        context=browser.new_context()
        pages=[context.new_page(),context.new_page()]
        for p in pages: p.goto(url)
        a,b=pages[order],pages[1-order]
        play(a,'LU');plot(b,'The Crooked Row');play(b,'RU')
        plot(a,'Hedgerow Gate');play(a,'D')
        plot(b,'Windfall Lane')
        expect(b.locator('#feedback')).to_contain_text('Plot harvested',timeout=700)
        plot(a,'The Crooked Row');expect(a.locator('#left')).to_have_text('4');play(a,'LD')
        plot(b,'Hedgerow Gate');expect(b.locator('#left')).to_have_text('6')
        b.keyboard.press('r');plot(b,'Windfall Lane');b.keyboard.press('r')
        play(b,'LRLU')
        expect(b.locator('#feedback')).to_contain_text('Plot harvested')
        b.get_by_role('button',name='Plot atlas',exact=True).click()
        expect(b.get_by_role('dialog')).to_contain_text('2 of 8 harvested')
        expect(b.get_by_role('button',name='Windfall Lane',exact=False)).to_contain_text('Best 2')
        context.close()
    print('R1: two tab creation orders preserve both wins, the shorter best, and a partial attempt on a third plot.')

def native_focus(browser,url):
    page=browser.new_page();page.goto(url);play(page,'LU')
    opener=page.get_by_role('button',name='Replay harvest')
    opener.focus();page.keyboard.press('Enter')
    forward=page.get_by_role('button',name='Next tilt');forward.focus()
    for i in [1,2]:
        page.keyboard.press('Space')
        expect(page.locator('#feedback')).to_contain_text(str(i)+' / 2',timeout=700)
    expect(page.get_by_role('button',name='Return to play')).to_be_focused()
    page.keyboard.press('Space');expect(opener).to_be_focused()
    page.locator('#replay').focus();page.keyboard.press('Enter');page.keyboard.press('Escape')
    expect(page.locator('#replay')).to_be_focused()
    page.close();print('R2: Space twice advances replay. Completion focuses Return; leaving restores each original opener.')

def small_hud(browser,url):
    ctx=browser.new_context(viewport={'width':320,'height':568},has_touch=True,is_mobile=True,device_scale_factor=1)
    p=ctx.new_page();p.goto(url);check_layout(p)
    for step in range(2):
        board=p.locator('#board').bounding_box();hud=p.locator('#board-budget')
        assert board['y']>=0 and board['y']+board['height']<=568
        expect(hud).to_be_visible(timeout=700);bounds=hud.bounding_box()
        assert 0<=bounds['y']<board['y'] and bounds['y']+bounds['height']<=568
        expect(hud).to_contain_text(str(4-step)+' tilts left')
        if step==0:swipe(p,ctx,-60,0)
    shot(p,'mobile-320-v3.png');ctx.close()
    print('R3: 320×568 starter board and updated budget fit without scrolling; touch swipe charged exactly one tilt.')

def scout(browser,url):
    p=browser.new_page(viewport={'width':1366,'height':900});p.goto(url)
    plot(p,'Hedgerow Gate')
    p.get_by_role('button',name='Scout a tilt').click()
    p.keyboard.press('ArrowDown')
    expect(p.locator('#feedback')).to_contain_text('Pear stops at A4, behind Apple')
    expect(p.locator('#forecast-layer .scout-path')).to_have_count(2)
    expect(p.locator('#left')).to_have_text('7')
    shot(p,'scout-v3.png')
    p.keyboard.press('Escape');expect(p.locator('#forecast-layer .scout-path')).to_have_count(0)
    expect(p.locator('#scout')).to_be_focused()
    plot(p,'Windfall Lane');p.locator('#scout').click();p.keyboard.press('ArrowLeft')
    p.keyboard.press('Enter');expect(p.locator('#left')).to_have_text('3')
    p.locator('#scout').click();p.keyboard.press('ArrowLeft')
    expect(p.get_by_role('button',name='Use this tilt')).to_be_disabled()
    p.keyboard.press('ArrowUp');expect(p.locator('#feedback')).to_contain_text('basket')
    p.get_by_role('button',name='Use this tilt').click()
    expect(p.locator('#feedback')).to_contain_text('Plot harvested');p.close()
    print('V3: inspected an occupancy-dependent forecast, canceled without spending, predicted a blocked tilt and two catches, then committed from keyboard and button.')

def old_save(browser,url):
    ctx=browser.new_context()
    ctx.add_init_script("""localStorage.setItem('tilt-orchard-campaign-v1',JSON.stringify({version:1,selected:1,attempts:['LU','RU'],best:['LU']}));""")
    p=ctx.new_page();p.goto(url);expect(p.locator('#left')).to_have_text('4')
    plot(p,'Windfall Lane');expect(p.locator('#feedback')).to_contain_text('Plot harvested')
    p.keyboard.press('r');p.reload();expect(p.locator('#left')).to_have_text('4')
    p.locator('#atlas').click();expect(p.get_by_role('button',name='Windfall Lane',exact=False)).to_contain_text('Best 2')
    ctx.close();print('V1 legacy selected plot, partial turn, winning route and explicit restart survive migration.')

if __name__=='__main__':
    errors=[]
    with serving() as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for check in [stale_pages,native_focus,small_hud,scout,old_save]:
            try:check(browser,url)
            except Exception as e:
                errors.append(check.__name__+': '+str(e).splitlines()[0])
        browser.close()
    if errors:raise SystemExit('\n'.join(errors))

"""Actual pages sharing the same origin, exercising persisted progress and replay."""
import time
from playwright.sync_api import expect

def play(page, route):
    for op in route:
        page.locator(f'[data-op="{op}"]').click()

def verify_tabs(browser, url):
    context=browser.new_context()
    a=context.new_page()
    b=context.new_page()
    for page in (a,b):
        page.goto(url)
        expect(page.locator('#levelname')).to_have_text('首件托运')
    play(a,'OTI')
    play(b,'W')
    a.reload()
    expect(a.locator('#clock')).to_have_text('第 02 拍')
    expect(a.locator('#saved')).to_contain_text('1/6',timeout=1500)
    print("Stale tab wait preserved the winning route; latest workspace resumed at tick 2")
    for page in (a,b):
        page.locator('#reset').click()
    # Two different winning routes in one chapter. Both browsers activate the final
    # action at the same target wall time, without a coordination lock in the app.
    play(a,'WOT')
    play(b,'OT')
    send_at=int(time.time()*1000)+1000
    for page in (a,b):
        page.evaluate('when => setTimeout(() => document.querySelector(\'[data-op="I"]\').click(), Math.max(0,when-Date.now()))', send_at)
    for page in (a,b):
        expect(page.locator('#endtitle')).to_have_text('本班行李已签收')
        expect(page.locator('#bestScore')).to_contain_text('3 拍')
    assert a.evaluate("""() => [3,4].every(n=>Boolean(localStorage.getItem('carouselShift.v2.score.01.'+n)))""")
    a.locator('#chapter').select_option('1')
    play(a,'OOIITI')
    expect(b.locator('#saved')).to_contain_text('2/6')
    b.locator('#reset').click()
    b.reload()
    b.locator('#bestReplay').click()
    expect(b.locator('#code')).to_have_value('CS1/01/OTI')
    expect(b.locator('#replayScore')).to_contain_text('与最短相同')
    for _ in 'OTI': b.locator('#nextframe').click()
    expect(b.locator('#frame')).to_contain_text('全部签收')
    b.locator('#close').click()
    expect(b.locator('#clock')).to_have_text('第 01 拍')
    print("Same-chapter simultaneous 4/3-tick wins retained 3; two chapters propagated live; one-click best replay survived reset and reload")
    context.close()
    legacy=browser.new_context()
    page=legacy.new_page()
    page.goto(url)
    page.evaluate("""() => localStorage.setItem('carouselShift.v1',JSON.stringify({
        current:'CS1/01/O',best:{'01':'WOTI','02':'W','03':'X','99':'n/a'}}))""")
    page.reload()
    expect(page.locator('#clock')).to_have_text('第 02 拍')
    expect(page.locator('#saved')).to_contain_text('1/6')
    page.locator('#bestReplay').click()
    expect(page.locator('#code')).to_have_value('CS1/01/WOTI')
    expect(page.locator('#replayScore')).to_contain_text('多 1 拍')
    page.locator('#close').click()
    play(page,'TI')
    page.evaluate("() => localStorage.removeItem('carouselShift.v1')")
    page.reload()
    expect(page.locator('#bestScore')).to_contain_text('3 拍')
    expect(page.locator('#saved')).to_contain_text('1/6')
    print("Legacy partial route and 4-tick best migrated; corrupted and nonwinning legacy records ignored; new 3-tick best persisted independently")
    legacy.close()

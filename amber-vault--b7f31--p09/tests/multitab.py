"""Ordinary player interactions from two tabs on the same origin."""
def test_tabs(browser, url):
    ctx = browser.new_context()
    a,b = ctx.new_page(),ctx.new_page()
    keys = dict(U='ArrowUp',R='ArrowRight',D='ArrowDown',L='ArrowLeft')
    def walk(tab, route):
        for d in route: tab.keyboard.press(keys[d])
    def open_room(tab, number):
        tab.locator('#chambers').click()
        tab.locator('dialog .row').nth(number-1).click()
    a.goto(url); b.goto(url)
    walk(a,'UURRRR'); a.locator('#undo').click()
    assert a.locator('#steps').inner_text()=='9' and a.locator('#record').inner_text()=='Best 6 steps'
    open_room(b,2); walk(b,'R')
    a.reload(); open_room(a,1)
    assert a.locator('#steps').inner_text()=='9' and a.locator('#record').inner_text()=='Best 6 steps', (
        'Another chamber erased progress: '+a.locator('#steps').inner_text()+' remaining, '+a.locator('#record').inner_text())
    # Slower completion must never replace the shorter certificate in another tab.
    open_room(b,1); b.locator('#restart').click(); walk(b,'UDUURRRR')
    assert b.locator('#record').inner_text()=='Best 6 steps'
    a.reload()
    assert a.locator('#resultDesc').inner_text()=='Sealed 1 of 1 in 8 steps.'
    assert a.locator('#record').inner_text()=='Best 6 steps'
    open_room(a,2)
    assert a.locator('#steps').inner_text()=='17'
    ctx.close()
    return {'cross_chamber_turns':[5,1],'same_chamber_latest_steps':8,'shortest_record':6}

def test_legacy(browser,url):
    ctx=browser.new_context()
    page=ctx.new_page();page.goto(url)
    page.evaluate("""() => localStorage.setItem('amber-vault.cabinet.v1',JSON.stringify({
        selected:1,runs:['UURRR','R','','',''],bests:['UURRRR',null,null,null,null]}))""")
    page.evaluate("() => {localStorage.removeItem('amber-vault.cabinet.v2.selected'); sessionStorage.clear()}")
    page.reload()
    assert page.locator('#name').inner_text()=='The Dogleg' and page.locator('#steps').inner_text()=='17'
    page.locator('#chambers').click(); page.locator('dialog .row').first.click()
    assert page.locator('#steps').inner_text()=='9' and page.locator('#record').inner_text()=='Best 6 steps'
    page.locator('#restart').click();page.reload()
    assert page.locator('#steps').inner_text()=='14' and page.locator('#record').inner_text()=='Best 6 steps'
    ctx.close()
    return {'legacy_save':'two V1 runs and best restored, explicit restart retained after reload'}

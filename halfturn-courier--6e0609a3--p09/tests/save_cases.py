"""Load legacy-shaped and inconsistent v1 records from browser storage."""
from playwright.sync_api import expect

def check_saved_games(page):
    def restore(obj):
        page.evaluate("""obj => localStorage.setItem('halfturn-courier.v1',JSON.stringify(obj))""",obj)
        page.reload()
        expect(page.locator('#board svg')).to_have_count(1)
    def saved():
        return page.evaluate("JSON.parse(localStorage.getItem('halfturn-courier.v1'))")
    for bad in [{},{'0':'L'},{'0':'FF!F'},{'0':None}]:
        restore({'active':0,'paths':{'0':'FFFF'},'best':bad})
        expect(page.locator('#status')).to_contain_text('个人最少 4 步')
        assert saved()['best']['0']=='FFFF'
        page.reload()
        expect(page.locator('#status')).to_contain_text('个人最少 4 步')
    restore({'active':0,'paths':{'0':'FFFF'}})
    assert saved()['best']['0']=='FFFF'
    restore({'active':0,'paths':{'0':'RRRRFFFF'},'best':{'0':'FFFF'}})
    expect(page.locator('#status')).to_contain_text('本趟 8 步，个人最少 4 步')
    restore({'active':0,'paths':{'0':'FF'}})
    expect(page.locator('#moves')).to_have_text('02 步')
    expect(page.locator('#face')).to_contain_text('反面')
    restore({'active':0,'paths':{'0':'X'},'best':{'0':'FFFF'}})
    expect(page.locator('#moves')).to_have_text('00 步')
    page.locator('#routes').click()
    expect(page.locator('[data-route="0"]')).to_contain_text('已投 · 4 步')
    page.keyboard.press('Escape')
    page.evaluate("localStorage.clear()")
    page.reload()

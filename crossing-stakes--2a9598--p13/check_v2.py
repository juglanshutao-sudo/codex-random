"""Test actual computed accessibility names and live announcements in Chromium."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:4443'
out=Path(sys.argv[2]) if len(sys.argv)>2 else base/'evidence/v2'
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':1280,'height':800})
    page.goto(url); notes=[]
    def press(c):page.locator('[data-c="'+c+'"]').click()
    def reset():page.locator('#resetBtn').click();page.locator('#seedGo').click()
    for i,detail in [(0,'选 1 + 3 = 4，余组 5 + 4 = 9'),(2,'选 1 + 5 = 6，余组 3 + 4 = 7')]:
        press(f'pick:{i}')
        status=page.get_by_role('status').inner_text()
        assert detail in status,status
        page.locator('#reviewBtn').click()
        review=page.locator('.pairRecord').inner_text()
        assert detail in review and '实际前进 2 格' in review,review
        assert page.get_by_role('dialog',name='决策回放').is_visible()
        notes.append({'cmd':f'pick:{i}','status':status,'review':review})
        page.locator('#closeDialog').click();reset()
    for c in json.loads((base/'examples/win.json').read_text())['commands']:
        if c.startswith('pick'):
            for opt in page.locator('button.option:enabled').all():
                visible=opt.inner_text().replace(' ','').splitlines()
                name=opt.get_attribute('aria-label')
                inc=int(opt.inner_text().rsplit('+',1)[1])
                assert '前进'+str(inc)+'格' in name
                assert page.get_by_role('button',name=name,exact=True).count()>=1
        press(c)
        status=page.get_by_role('status').inner_text()
        if '本可走 2 格，实际前进 1 格' in status:notes.append({'summit_clip':status})
    assert any('summit_clip' in entry for entry in notes)
    (out/'accessibility.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False)+'\n')
    b.close()

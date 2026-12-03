"""Use python flow.py <project> and local headless Chromium."""
import json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=b.new_context(viewport=dict(width=320,height=720),has_touch=True,is_mobile=True)
    ctx.route('http://localhost/**',lambda r:r.fulfill(path=root/(r.request.url.split('localhost/',1)[1] or 'index.html')))
    tab=ctx.new_page();errors=[];tab.on('pageerror',lambda e:errors.append(str(e)));tab.goto('http://localhost')
    print('Chromium',b.version,'320x720; horizontal fit',tab.evaluate('innerWidth===document.documentElement.scrollWidth'))
    tab.locator('#mode').tap()
    session=[]
    for k in range(3):
        values=[]
        assert tab.locator('#reveal').is_disabled()
        for i in range(5):
            tab.locator('#positions button').nth(i).tap()
            cue=tab.locator('#cue').inner_text()
            values.append(cue.count('●'))
            assert 1<=values[-1]<=5
            tab.wait_for_function('(n)=>document.getElementById("progress").textContent.includes("已听 "+n+"/5")',arg=i+1)
        response=[(value+2)%5 for value in values] if k!=1 else [0]*5
        for i,v in enumerate(response):
            tab.locator('select').nth(i).select_option(str(v))
        score=sum((values[i]==values[j])==(response[i]==response[j]) for i in range(5) for j in range(i))
        tab.locator('#reveal').tap();assert str(score)+' 对' in tab.locator('.score').inner_text()
        if k==1:assert tab.locator('#compare').is_visible()
        print('round',k+1,'heard pulse identities',values,'guess',response,'score',score,flush=True)
        session.append(score);tab.locator('#next').tap()
    tab.locator('#save').tap()
    with tab.expect_download() as event:tab.locator('#export').tap()
    tree=ET.parse(event.value.path());print('SVG text:',[t.text for t in tree.iter('{http://www.w3.org/2000/svg}text')])
    tab.reload();tab.locator('#toShelf').tap()
    entry=tab.evaluate("JSON.parse(localStorage.getItem('fiveIncenses.gallery.v1'))")[0]
    print('stored round keys',[sorted(row.keys()) for row in entry['rounds']],'reloaded shelf',tab.locator('.shelfItem').count(),'errors',errors)
    assert [row['score'] for row in entry['rounds']]==session and not errors
    b.close()

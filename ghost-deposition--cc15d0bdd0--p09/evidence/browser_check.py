"""With Playwright for Python and Chromium installed, test the running local server."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(os.environ.get("GHOST_TEST_OUT", Path(__file__).resolve().parent / "v2"))
OUT.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('GHOST_TEST_URL', 'http://127.0.0.1:8769')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),
                                 args=['--no-sandbox','--disable-dev-shm-usage','--disable-crash-reporter','--disable-breakpad'])
    for name,w,h in [('desktop',1280,820),('phone',390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h})
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(URL)
        page.locator('#letter').wait_for()
        page.locator('#rulesBtn').click()
        assert 'longer house word' in page.locator('#dbody').inner_text()
        page.locator('#close').click()
        page.locator('#wordsBtn').click()
        page.locator('#query').fill('gho')
        assert 'GHOST' in page.locator('#wordlist').inner_text()
        page.locator('#close').click()
        page.locator('#modeBtn').click()
        page.locator('#duo').click()
        page.locator('#dialog').wait_for(state='hidden')
        assert page.locator('#modeName').inner_text().lower()=='two players'
        page.get_by_role('button',name='Play letter').click()
        assert 'one letter' in page.locator('#error').inner_text()
        page.locator('#letter').fill('g')
        page.locator('#proof').fill('gadget')
        page.get_by_role('button',name='Play letter').click()
        page.get_by_role('button',name='Open my turn').wait_for()
        assert 'GHOST' not in page.evaluate("document.querySelector('#action').textContent")
        assert page.locator('#proof').count()==0
        page.reload()
        page.get_by_role('button',name='Open my turn').click()
        page.locator('#letter').fill('h')
        page.locator('#proof').fill('ghost')
        page.get_by_role('button',name='Play letter').click()
        page.get_by_role('button',name='Open my turn').click()
        page.locator('#letter').focus()
        assert 'Challenge Player Two on GH.' in page.locator('#challengeHint').inner_text()
        assert 'GADGET' not in page.request.get(URL+'/state').text()
        page.screenshot(path=OUT/(name+'.png'),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.locator('#challenge').click()
        page.get_by_text('Witness accepted.').wait_for()
        assert 'GHOST is a house word extending GH' in page.locator('#action').inner_text()
        assert page.locator('#moveCount').inner_text()=='3 actions'
        assert 'Player One challenged Player Two on GH' in page.locator('#moves').inner_text()
        assert 'Player One takes G.' in page.locator('#moves').inner_text()
        assert 'GADGET' not in page.request.get(URL+'/state').text()
        page.screenshot(path=OUT/(name+'-verdict.png'),full_page=True)
        for rnd in range(4):
            page.get_by_role('button',name='Open next round').click()
            page.get_by_role('button',name='Open my turn').click()
            page.locator('#letter').fill('x')
            page.get_by_role('button',name='Play letter').click()
            page.get_by_role('button',name='Open my turn').click()
            page.locator('#challenge').click()
        page.get_by_role('button',name='Review match').click()
        with page.expect_download() as d: page.locator('#save').click()
        replay=json.loads(Path(d.value.path()).read_text())
        assert replay['finished'] and replay['score']==[5,0]
        assert len(replay['rounds'])==5 and replay['rounds'][0]['moves'][1]['proof']=='GHOST'
        assert replay['rounds'][0]['moves'][0]['proof']=='GADGET'
        print(name,w,h,'| GH/GHOST -> accepted; four X/blank bluffs called | downloaded score',replay['score'],'| JS errors',errors)
        assert not errors
        page.close()
    browser.close()

"""Play seven rounds as both seats and verify the reader in a new browser session."""
import copy
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

HOME_DIR=Path(__file__).resolve().parent
OUT=Path(os.environ.get("GHOST_TEST_OUT", HOME_DIR/'v3'))
OUT.mkdir(parents=True,exist_ok=True)
URL=os.environ.get('GHOST_TEST_URL','http://127.0.0.1:8769')
SCRIPT=[
    ([('g','gadget'),('h','ghost')], True, 'proof', [1,0]),
    ([('x','')], True, 'unsupported', [2,0]),
    ([('g','game'),('a','game'),('m','game'),('e','')], False, 'terminal', [2,1]),
    ([('q','queen')], True, 'proof', [3,1]),
    ([('a','apple'),('b','apple')], True, 'unsupported', [3,2]),
    ([('z','zebra')], True, 'proof', [4,2]),
    ([('b','bzzz')], True, 'unsupported', [5,2]),
]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),
                              args=['--no-sandbox','--disable-dev-shm-usage','--disable-breakpad'])
    for label,width,height in [('desktop',1280,820),('phone',390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(URL)
        page.locator('#modeBtn').click()
        page.locator('#duo').click()
        page.locator('#dialog').wait_for(state='hidden')
        assert page.locator('#modeName').inner_text().lower()=='two players'
        print(f'{label} {width}×{height}')
        for num,(letters,challenge,reason,score) in enumerate(SCRIPT,1):
            if num>1:
                page.get_by_role('button',name='Open next round').click()
                page.get_by_role('button', name='Open my turn').click()
            for idx,(letter,witness) in enumerate(letters):
                page.locator('#letter').fill(letter)
                page.locator('#proof').fill(witness)
                page.get_by_role('button',name='Play letter').click()
                if challenge or idx<len(letters)-1:
                    page.get_by_role('button',name='Open my turn').wait_for()
                    assert page.locator('#proof').count()==0
                    page.get_by_role('button',name='Open my turn').click()
            if num==1:
                expect(page.locator('#challengeHint')).to_contain_text('Challenge Player Two on GH')
                page.locator('#recordBtn').click()
                expect(page.locator('#readInfo')).to_have_text('Witness sealed.')
                page.locator('#previous').click()
                expect(page.locator('#readInfo')).to_have_text('Witness sealed.')
                page.locator('#close').click()
                page.locator('#letter').focus()
                page.screenshot(path=OUT/(label+'-turn.png'),full_page=True)
            if challenge: page.locator('#challenge').click()
            page.get_by_role('button',name='Review match' if num==7 else 'Open next round').wait_for()
            state=page.request.get(URL+'/state').json()
            result=state['rounds'][-1]['result']
            assert result['score']==score and result['reason']==reason
            if challenge:
                claimant=1-result['challenger']
                expect(page.locator('#moves')).to_contain_text(state['names'][result['challenger']]+' challenged '+state['names'][claimant])
            if num<7:
                assert 'GADGET' not in json.dumps(state)
            print(f' R{num}: {state["rounds"][-1]["moves"][-1]["prefix"]} | '+page.locator('#moves .receipt').inner_text()+' | '+str(score))
            if num==1:
                page.locator('#recordBtn').click()
                expect(page.locator('#readActor')).to_have_text('Player One challenged Player Two on GH.')
                expect(page.locator('#readInfo')).to_contain_text('Player One takes G.')
                page.locator('#previous').click()
                expect(page.locator('#readInfo')).to_have_text('Witness sealed.')
                page.locator('#close').click()
        page.get_by_role('button',name='Review match').click()
        with page.expect_download() as event:page.locator('#save').click()
        saved=OUT/(label+'-match.json')
        event.value.save_as(saved)
        archive=json.loads(saved.read_text())
        assert archive['score']==[5,2]
        page.close()
        page=browser.new_page(viewport={'width':width,'height':height})
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(URL)
        page.locator('#letter').wait_for()
        before=page.request.get(URL+'/state').json()
        page.locator('#recordBtn').click()
        page.locator('#openFile').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{'})
        expect(page.locator('#fileError')).to_contain_text('Choose a readable JSON')
        fake=copy.deepcopy(archive);fake['rounds'][0]['result']['challenger']=1
        page.locator('#openFile').set_input_files({'name':'wrong.json','mimeType':'application/json','buffer':json.dumps(fake).encode()})
        expect(page.locator('#fileError')).to_contain_text('Round 1 cannot be verified')
        page.locator('#openFile').set_input_files(saved)
        expect(page.locator('#dsub')).to_have_text('Verified file')
        page.locator('#readRound').select_option('0')
        expect(page.locator('#readInfo')).to_have_text('Sealed witness: GADGET.')
        expect(page.locator('#previous')).to_be_disabled()
        page.locator('#forward').click()
        expect(page.locator('#readFrag')).to_have_text('GH')
        page.locator('#readRuling').select_option(label='R01 · Challenge · GH')
        expect(page.locator('#readCount')).to_contain_text('ACTION 03 OF 03')
        expect(page.locator('#readScore')).to_contain_text('Player One 1 / Player Two 0')
        page.screenshot(path=OUT/(label+'-replay.png'))
        page.locator('#readRuling').select_option(label='R02 · Challenge · X')
        expect(page.locator('#readActor')).to_have_text('Player Two challenged Player One on X.')
        expect(page.locator('#readInfo')).to_contain_text('Player One takes H.')
        page.locator('#readRuling').select_option(label='R03 · Word completed · GAME')
        expect(page.locator('#readActor')).to_have_text('Player Two played E.')
        expect(page.locator('#readInfo')).to_contain_text('Player Two takes G.')
        page.locator('#readRound').select_option('6')
        page.locator('#forward').click()
        expect(page.locator('#forward')).to_be_disabled()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.locator('#close').click()
        assert before==page.request.get(URL+'/state').json()
        assert not errors,errors
        print(' Download reopened in a new session. Malformed JSON and changed challenger rejected. Live table unchanged. JS errors:',errors)
        page.close()
    browser.close()

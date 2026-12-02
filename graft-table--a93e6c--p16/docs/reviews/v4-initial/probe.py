"""Independent P16 audit. python3 probe.py /path/to/extracted/P16 [output_directory]"""
import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright

project = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2] if len(sys.argv) > 2 else '.').resolve()
out.mkdir(parents=True, exist_ok=True)
key = 'orchard.graft-table.v3'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(project)))
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
def tab(ctx):
    p = ctx.new_page()
    p.goto(url)
    expect(p.locator('html')).to_have_attribute('data-ready','true')
    return p
def snapshot(p):
    p.locator('#transfer').click()
    data = json.loads(p.locator('#record').input_value())
    p.locator('#dismiss').click()
    return data
def waiting_turn(p, n):
    if n < 12:
        expect(p.locator('#season')).to_contain_text(f'第 {n+1} / 12')
    else:
        expect(p.locator('#end')).to_be_visible()
def log(name, data):
    print(json.dumps({'check': name, **data}, ensure_ascii=False),flush=True)
def journal(p, js):
    return p.evaluate("""([op,arg]) => new Promise((ok,fail)=>{
        const open=indexedDB.open('graft-table-journal',1);
        open.onerror=()=>fail(open.error);
        open.onsuccess=()=>{
            const db=open.result;
            const tx=db.transaction('saves',op==='read'?'readonly':'readwrite');
            const st=tx.objectStore('saves');
            const req=op==='read'?st.get('current'):st.put(arg,'current');
            tx.oncomplete=()=>{db.close();ok(req.result)};
            tx.onabort=()=>{db.close();fail(tx.error)};
        };
    })""",js)
def disk(p):
    return json.loads(journal(p, ['read',None]))
def first_fruit(p):
    p.locator('[data-contract="1"]').click()
    p.locator('[data-face="1"]').click()
    p.locator('[data-pos="17"]').click()
    waiting_turn(p,1)
def invalid_journal(browser):
    ctx=browser.new_context()
    p=tab(ctx)
    first_fruit(p)
    for n in (2,3,4):
        p.locator('#rest').click()
        waiting_turn(p,n)
    original=snapshot(p)
    mirrored=p.evaluate('k=>localStorage.getItem(k)',key)
    assert json.loads(mirrored)['log'] == original['log']
    # Standard corruption fixture: only the authoritative copy is truncated.
    corrupt='{"format":"graft-table/3","seed":1601,"log":['
    journal(p,['write',corrupt])
    p.reload()
    expect(p.locator('html')).to_have_attribute('data-ready','true')
    notice=p.locator('#status').inner_text()
    shown=snapshot(p)
    journal_before=journal(p,['read',None])
    mirror_before=p.evaluate('k=>localStorage.getItem(k)',key)
    p.screenshot(path=str(out/'corrupt-reload.png'),full_page=True)
    dialogs=[]
    p.on('dialog',lambda d:(dialogs.append(d.message), d.dismiss()))
    p.locator('#rest').click()
    p.wait_for_function("k=>JSON.parse(localStorage.getItem(k)).log.length===1",arg=key,timeout=3000)
    saved=disk(p)
    log('damaged journal with valid same-revision mirror',
        {'before_damage':original, 'reload_display':shown, 'notice':notice,
         'starting_journal_preserved':journal_before==corrupt,
         'available_mirror_turns_before_click':len(json.loads(mirror_before)['log']),
         'dialogs_on_normal_rest':dialogs, 'journal_after_click':saved,
         'mirror_after_click_turns':len(json.loads(p.evaluate('k=>localStorage.getItem(k)',key))['log'])})
    ctx.close()
def shared_live(browser):
    ctx=browser.new_context()
    a,b=tab(ctx),tab(ctx)
    first_fruit(a)
    expect(b.locator('#conflict')).to_be_visible()
    b.locator('#sync').click()
    waiting_turn(b,1)
    b.locator('#transfer').click()
    b.locator('#inspect').click()
    expect(b.locator('#accept')).to_be_visible()
    old=b.locator('#receipt').inner_text()
    a.locator('#rest').click()
    waiting_turn(a,2)
    expect(b.locator('#conflict')).to_be_visible()
    b.locator('#accept').click()
    after=b.locator('#receipt').inner_text()
    log('handoff becomes stale between verification and acceptance', {
        'receipt_before_foreign_turn':old,'receipt_after_click':after,'accept_visible':b.locator('#accept').is_visible(),
        'accept_enabled':b.locator('#accept').is_enabled(),'dialog_open_after_click':b.locator('#handoff').is_visible(),
        'sync_outside_modal':b.locator('#sync').evaluate("e=>!e.closest('dialog')"),
        'written_turns':len(disk(a)['log'])})
    b.screenshot(path=str(out/'stale-handoff.png'),full_page=True)
    b.locator('#dismiss').click()
    remain=snapshot(b)
    assert len(remain['log'])==1
    b.locator('#sync').click()
    waiting_turn(b,2)
    assert snapshot(b)==snapshot(a)
    ctx.close()
def imported_view(browser, final):
    ctx=browser.new_context(viewport={'width':390,'height':844},has_touch=True)
    p=tab(ctx)
    first_fruit(p)
    before=disk(p)
    p.locator('#transfer').tap()
    p.locator('#record').fill(json.dumps(final))
    p.locator('#inspect').tap()
    receipt=p.locator('#receipt').inner_text()
    controls=p.locator('#handoff button:visible').all_inner_texts()
    prompted=[]
    p.once('dialog',lambda d:(prompted.append(d.message),d.dismiss()))
    p.locator('#accept').tap()
    assert disk(p)==before
    log('inspect a friend’s completed game from an active recipient orchard',{
        'sender_steps':len(final['log']),'recipient_turns':len(before['log']),'receipt':receipt,
        'available_controls':controls,'on_accept':prompted,'cancelling_preserved_local_game':True})
    p.locator('#dismiss').tap()
    invalid=json.dumps({'format':'graft-table/3','seed':1601,'log':[{'face':1,'rot':0,'pos':0}]})
    p.locator('#transfer').tap()
    p.locator('#record').fill(invalid)
    p.locator('#inspect').tap()
    rejected=p.locator('#receipt').inner_text()
    assert p.locator('#accept').is_hidden() and disk(p)==before
    p.locator('#record').fill(json.dumps(final))
    p.locator('#inspect').tap()
    p.once('dialog',lambda d:d.accept())
    p.locator('#accept').tap()
    expect(p.locator('#handoff')).to_be_hidden()
    waiting_turn(p,12)
    p.reload()
    waiting_turn(p,12)
    assert snapshot(p)==final
    p.screenshot(path=str(out/'mobile-final.png'),full_page=True)
    log('conflicting input rejects safely and valid finished transfer persists',{
        'rejected':rejected,'final':p.locator('#end').inner_text(),'horizontal_overflow':
             p.evaluate('document.documentElement.scrollWidth>innerWidth')})
    ctx.close()
def lifecycle(browser):
    ctx=browser.new_context(viewport={'width':1280,'height':900})
    p=tab(ctx)
    def keyboard_activate(test):
        for count in range(65):
            element=p.evaluate("() => {let e=document.activeElement;return [e.id,e.dataset.contract,e.dataset.face,e.dataset.pos,e.matches('button.legal')]}")
            if test(element):
                p.keyboard.press('Enter')
                return element
            p.keyboard.press('Tab')
        raise AssertionError('Target unreachable with Tab')
    keyboard_activate(lambda e:e[0]=='rules')
    expect(p.locator('#manual')).to_be_visible()
    p.keyboard.press('Escape')
    expect(p.locator('#manual')).to_be_hidden()
    keyboard_activate(lambda e:e[1]=='1')
    keyboard_activate(lambda e:e[2]=='1')
    keyboard_activate(lambda e:e[0]=='rotate')
    selected=keyboard_activate(lambda e:e[4])
    waiting_turn(p,1)
    after_placement=p.evaluate("document.activeElement.outerHTML.slice(0,110)")
    entries=[snapshot(p)['log'][-1]]
    p.on('dialog',lambda d:d.accept())
    score_frames=[0,int(p.locator('#score').inner_text())]
    for n in range(2,13):
        if n in (4,7,10):
            p.locator('[data-contract="1"]').click()
        # Use the first visibly legal non-replacement tile from an offered die and rotation.
        # Rotate while needed. At the fifth hand intentionally rest.
        placed=False
        if n!=5:
            for face in p.locator('.die').all():
                face.click()
                for _ in range(4):
                    free=p.locator('.cell.legal:not(.occupied)')
                    if free.count():
                        free.first.click()
                        placed=True
                        break
                    p.locator('#rotate').click()
                if placed:
                    break
        if not placed:
            p.locator('#rest').click()
        waiting_turn(p,n)
        entries.append(snapshot(p)['log'][-1])
        score_frames.append(int(p.locator('#score').inner_text()))
        if n==6:
            p.reload()
            waiting_turn(p,6)
            assert snapshot(p)['log']==entries
    result=snapshot(p)
    assert len(entries)==12 and entries==result['log']
    settled=p.locator('#end li').all_inner_texts()
    p.screenshot(path=str(out/'desktop-final.png'),full_page=True)
    p.locator('#review').click()
    p.keyboard.press('Home')
    replay_scores=[]
    for i in range(13):
        expect(p.locator('#cursor')).to_have_text(f'{i} / 12')
        replay_scores.append(int(p.locator('#score').inner_text()))
        if i==4:
            export_when_viewing=snapshot(p)
        if i<12:
            p.locator('#scrub').press('ArrowRight')
    assert replay_scores==score_frames
    p.locator('#resume').click()
    waiting_turn(p,12)
    p.reload()
    waiting_turn(p,12)
    end=disk(p)
    log('keyboard and complete lifecycle',{
        'first_placement_target':selected[3], 'focus_after_placement':after_placement,
        'actions':entries,'live_and_replay_scores':score_frames,'receipts':settled,
        'frame_four_export_turns':len(export_when_viewing['log']),
        'both_refreshes_restored':len(end['log'])==12,'transfer_matches_live':export_when_viewing==result})
    p.locator('#restart').click()
    waiting_turn(p,0)
    assert snapshot(p)['seed']==result['seed']
    p.locator('#new').click()
    expect(p.locator('#seed')).not_to_have_text('园号 '+str(result['seed']))
    log('same and new orchard after conclusion',{'new_seed':snapshot(p)['seed']})
    ctx.close()
    return result

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    log('environment',{'browser':browser.version,'frozen_commit':'dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2'})
    invalid_journal(browser)
    shared_live(browser)
    completed=lifecycle(browser)
    imported_view(browser,completed)
    browser.close()
server.shutdown()

"""Capture one baseline, change a mapping and move L across its measured deadline."""
import json, os, sys, tempfile, threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from recording import Quiet, ROOT, exported, fresh
sys.path.insert(0,str(ROOT/'oracle'))
from reference import build,run

server=ThreadingHTTPServer(('127.0.0.1',48111),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
    tmp=Path(d);build(tmp)
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=fresh(browser);errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.locator('#term').fill('80');page.locator('#term').press('Enter')
    page.locator('#record').click()
    for k in 'jkl': page.keyboard.down(k)
    page.wait_for_timeout(200)
    for k in 'jkl': page.keyboard.up(k)
    page.locator('#record').click()
    assert '基准为键区录入，当前为键区录入' in page.locator('#trialContext').inner_text()
    page.locator('#edit').click()
    rules=json.loads(page.locator('#ruleText').input_value())
    events=json.loads(page.locator('#eventText').input_value())
    deadline=events[1]['t']+80
    rules[1]['action']='Enter';page.locator('#ruleText').fill(json.dumps(rules))
    page.locator('#apply').click()
    assert page.locator('#trialCards b').all_inner_texts()==['Tab','Enter','Enter']
    page.locator('#edge').select_option('2')
    page.locator('#at').fill(str(deadline+1));page.locator('#at').press('Enter')
    assert page.locator('#trialCards b').all_inner_texts()==['Tab','Enter','Esc + L']
    assert '当前为编辑输入' in page.locator('#trialContext').inner_text()
    assert page.locator('.comparison b').all_inner_texts()==[f'{deadline} ms',f'{deadline+1} ms']
    page.locator('#trialPanel details summary').click()
    record=ROOT/'examples/recording-rule-comparison.json'
    data=exported(page,record)
    original=data['reference']['session'];current=data['session']
    mixed={**current,'events':original['events']}
    native=[run(tmp,s) for s in (original,mixed,current)]
    assert native[2]==data['output']
    streams=page.locator('#trialStreams > div')
    def display(o,origin):
        arrow='↓' if o['edge']=='down' else '↑'
        kind='组合' if o['kind']=='combo' else '普通'
        return f"+{o['t']-origin} ms {kind} {o['key']} {arrow}"
    for i,s in enumerate((original,mixed,current)):
        assert streams.nth(i).locator('span').all_inner_texts()==[display(o,s['events'][0]['t']) for o in native[i]]
    for variant in data['comparison']:
        alt={**current,'events':[dict(e) for e in current['events']]}
        alt['events'][2]['t']=variant['t']
        assert variant['output']==run(tmp,alt)
    notes=page.locator('#trialNotes').inner_text()
    page.locator('#unpin').click();assert not page.locator('#trialPanel').is_visible()
    page.locator('#file').set_input_files(record)
    page.locator('#trialPanel').wait_for(state='visible')
    assert page.locator('#trialNotes').inner_text()==notes,(page.locator('#trialNotes').inner_text(),notes)
    assert page.locator('#trialCards b').all_inner_texts()==['Tab','Enter','Esc + L']
    page.locator('#trialPanel details').evaluate('(d)=>{d.open=false}')
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=str(ROOT/'evidence/v3-comparison-desktop.png'))
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#trialPanel').scroll_into_view_if_needed()
    page.screenshot(path=str(ROOT/'evidence/v3-comparison-narrow.png'))
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    # Select same-millisecond edges independently through narrow controls.
    coincide={**current,'events':[dict(e) for e in current['events']]}
    coincide['events'][1]['t']=coincide['events'][0]['t']
    temp=tmp/'same.json';temp.write_text(json.dumps(coincide))
    page.locator('#file').set_input_files(temp)
    page.locator('#trialPanel').wait_for(state='hidden')
    for i in (0,1):
        page.locator('#edge').select_option(str(i))
        assert page.locator('#at').input_value()==str(coincide['events'][0]['t'])
        assert page.locator('#edge').input_value()==str(i)
    page.locator('#pin').click();assert page.locator('#trialPanel').is_visible()
    page.locator('#record').click();page.keyboard.press('x');page.locator('#record').click()
    assert '基准为导入输入，当前为键区录入' in page.locator('#trialContext').inner_text()
    with page.expect_file_chooser() as chooser:page.locator('#otherTake').click()
    chooser.value.set_files(record)
    page.get_by_text('基准为导入输入，当前为编辑输入。',exact=False).wait_for()
    data2=exported(page,tmp/'both.json')
    assert data2['reference']['session']==coincide and data2['session']==current
    assert not errors,errors
    print(json.dumps({'browser':browser.version,'baseline':original,'current':current,'qmk_streams':native,
       'boundary_c_ms':[v['t'] for v in data['comparison']],'ui_notes':notes,'reopen_identical':True,
       'narrow_same_ms_edge_selection':True,'second_take_preserved_reference':True,'other_file_preserved_reference':True,'page_errors':errors},ensure_ascii=False,indent=2))
    browser.close()

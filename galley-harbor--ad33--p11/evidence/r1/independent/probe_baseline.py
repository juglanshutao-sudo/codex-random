"""First-pass independent browser probe. Technical strings only."""
import json, sys, shutil
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root,out=map(lambda v:Path(v).resolve(),sys.argv[1:3])
out.mkdir(exist_ok=True);sys.path.insert(0,str(root/'src'));from serve import create_server

def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def capture(page,name):
    with page.expect_download() as d:page.locator('#save').click()
    dest=out/(name+'.json');d.value.save_as(dest)
    return json.loads(dest.read_text())

with create_server(root) as server,sync_playwright() as p:
    t=Thread(target=server.serve_forever,daemon=True);t.start()
    uri=f'http://127.0.0.1:{server.server_port}/'
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    result={'kind':'TECH_ONLY, no human listening observations','chromium':browser.version,'runs':[]}
    for order,vp in [('ab',{'width':1120,'height':900}),('ba',{'width':360,'height':780})]:
        ctx=browser.new_context(viewport=vp,accept_downloads=True)
        page=ctx.new_page();loc=page.locator
        requested=[];page.on('request',lambda req:requested.append(req.url.split('/')[-3:]) if req.url.endswith('.flac') else None)
        page.goto(uri+'listen.html?order='+order); flags={'order':order,'viewport':vp}
        flags['can_reveal_without_play_or_note']=loc('#reveal').is_enabled()
        flags['page_includes_answer_visible_initial']=loc('#answer').is_visible()
        loc('#reveal').click()
        flags['empty_reveal_text']=loc('#answer').inner_text();flags['empty_first_reveal']=capture(page,'empty-reveal-'+order)['first_reveal']
        page.screenshot(path=out/('premature-'+order+'.png'))
        page.goto(uri+'listen.html?order='+order)
        flags['can_leave_for_labeled_mix']=loc('a[href="index.html"]').is_visible()
        def play(label):
            loc('#play'+label).click();page.wait_for_function("document.querySelector('#status').innerText.includes('播放中')");page.wait_for_function("parseFloat(document.querySelector('#time').textContent) > 0.45")
            loc('#stop').click()
        loc('#windows button').nth(2).click();play('B')
        loc('#windows button').nth(0).click();play('A')
        loc('#windows button').nth(2).click();play('A')
        for k in ['A','B','Same']:loc('#note'+k).fill('TECH_ONLY R1 ORIGINAL '+k)
        before=capture(page,'blind-before-'+order)
        page.screenshot(path=out/('blind-'+order+'.png'))
        loc('#reveal').click()
        for k in ['A','B','Same']:loc('#note'+k).fill('TECH_ONLY R1 AFTER '+k)
        after=capture(page,'blind-after-'+order)
        flags['pre_text_immutable']=after['records'][2]['before_any_reveal']['A']==before['records'][2]['A']==after['records'][2]['pre_reveal']['A']
        flags['mutable_main_A']=after['records'][2]['A']
        flags['actual_request_order']=['/'.join(x) for x in requested]
        flags['blind_export_top_keys']=list(before)
        flags['grouped_plays']={str(r['cue']):r['plays'] for r in before['records'] if r['plays']}
        flags['no_overflow']=page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        flags['post_reveal_answer']=loc('#answer').inner_text();result['runs'].append(flags);ctx.close()
    browser.close();server.shutdown();dump(out/'summary.json',result)

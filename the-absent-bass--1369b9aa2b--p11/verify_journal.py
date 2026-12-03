"""Play the blind phrase through each voice, measure output bins, and round-trip the notebook."""
import argparse
import functools
import hashlib
import http.server
import json
import shutil
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from verify_drafts import Quiet, ROOT

def check(out):
    out.mkdir(parents=True,exist_ok=True)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
        errors=[]
        page=browser.new_page(viewport={'width':1200,'height':960})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.add_init_script("""const old=AudioNode.prototype.connect;
        AudioNode.prototype.connect=function(...a){
          if(a[0]===this.context.destination){
            if(!window.meter){window.meter=this.context.createAnalyser();meter.fftSize=8192;meter.smoothingTimeConstant=0;}
            old.call(this,meter);
          }
          return old.apply(this,a)
        };
        window.bins=()=>{const bins=new Float32Array(meter.frequencyBinCount);meter.getFloatFrequencyData(bins);
          return [110,220,330].map(f=>{const k=Math.round(f*meter.fftSize/meter.context.sampleRate);
             return Math.round(Math.max(...bins.slice(k-1,k+2))*100)/100;})};""")
        page.goto(url);page.wait_for_function('score.length')
        assert page.locator('#scorePage').is_hidden() and page.locator('#ref').is_disabled()
        assert 'Hz' not in page.locator('body').inner_text() and page.locator('#shape').is_disabled()
        page.screenshot(path=out/'blind-desktop.png',full_page=True)
        levels={}
        for mode in [1,2,3]:
            page.locator(f'[data-clip="{mode}"]').click()
            page.wait_for_function('clipNodes.length>0');page.wait_for_timeout(870)
            levels[str(mode)]=page.evaluate('bins()')
            page.wait_for_function('clipMode===null')
        # The first note of movement I's phrase implies A2. Each sounding stem has a different strongest bin.
        f0,even,odd=levels['1'];assert even>f0+30 and even>odd+30,levels
        f0,even,odd=levels['2'];assert odd>f0+30 and odd>even+30,levels
        f0,even,odd=levels['3'];assert min(even,odd)>f0+30,levels
        page.locator('#shape').select_option('fall')
        page.reload();page.wait_for_function('score.length');assert page.locator('#shape').input_value()=='fall' and page.locator('#scorePage').is_hidden()
        page.locator('#reveal').click();assert 'A2 → C3 → B2' in page.locator('#comparison').inner_text()
        assert '一路下行' in page.locator('#comparison').inner_text()
        page.locator('#clipReference').click();page.wait_for_function('clipNodes.length>0');page.wait_for_timeout(450)
        levels['reference']=page.evaluate('bins()');f0,even,odd=levels['reference'];assert f0>max(even,odd)+30
        page.locator('#stopClip').click()
        for movement,choice,line in [(1,'rise','A2 → C3 → D3'),(2,'unsure','E3 → D3 → C3')]:
            page.locator('nav button').nth(movement).click()
            assert page.locator('#scorePage').is_hidden()
            page.locator('[data-clip="3"]').click();page.wait_for_function('clipMode===null && journal[chapter].heard.length>0')
            page.locator('#shape').select_option(choice);page.locator('#reveal').click()
            assert line in page.locator('#comparison').inner_text()
        with page.expect_download() as full:page.locator('header a').click()
        album=hashlib.sha256(Path(full.value.path()).read_bytes()).hexdigest()
        assert album==hashlib.sha256((ROOT/'audio/the-absent-bass.flac').read_bytes()).hexdigest()
        with page.expect_download() as dl:page.locator('#exportJournal').click()
        exported=Path(dl.value.path()).read_bytes()
        (out/'sample-listening.json').write_bytes(exported)
        data=json.loads(exported);assert [e['choice'] for e in data['movements']]==['fall','rise','unsure']
        fresh=browser.new_page(viewport={'width':360,'height':740});fresh.goto(url);fresh.wait_for_function('score.length')
        fresh.evaluate('localStorage.setItem(journalKey,"{")');fresh.reload();fresh.wait_for_function('score.length')
        assert '无法读取' in fresh.locator('#journalStatus').inner_text()
        fresh.locator('#journalFile').set_input_files({'name':'take.json','mimeType':'application/json','buffer':exported})
        fresh.wait_for_function('journal[0].revealed');fresh.reload();fresh.wait_for_function('score.length')
        assert fresh.evaluate('documentJournal()')==data
        bad=json.loads(exported);bad['movements'][0]['heard']=[9]
        fresh.locator('#journalFile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
        fresh.wait_for_function('document.getElementById("journalStatus").textContent.includes("文件未能读入")')
        assert fresh.evaluate('documentJournal()')==data
        fresh.locator('nav button').nth(1).click();fresh.locator('nav button').first.click()
        fresh.screenshot(path=out/'revealed-mobile.png',full_page=True)
        assert fresh.evaluate('document.documentElement.scrollWidth===innerWidth')
        fresh.evaluate("() => {Storage.prototype.setItem=()=>{throw Error('quota')};}")
        fresh.once('dialog',lambda d:d.accept())
        fresh.locator('#journalFile').set_input_files({'name':'valid.json','mimeType':'application/json','buffer':exported})
        fresh.wait_for_function('document.getElementById("journalStatus").textContent.includes("存储不可写")')
        assert fresh.evaluate('documentJournal()')==data and not errors
        log={'chromium':browser.version,'output_bins_db_110_220_330_hz':levels,
             'choices_by_automated_fixture':[e['choice'] for e in data['movements']],
             'pre_reveal_score_and_reference_hidden':True,'blind_choices_restore_before_reveal':True,
             'same_phrase_for_each_stem':True,'all_three_authored_contours_checked':True,
             'fresh_context_file_import_and_reload':True,'damaged_storage_and_malformed_input':True,
             'blocked_storage_retains_exportable_state':True,'release_download_sha256':album,'uncaught_errors':errors}
        (out/'journal.json').write_text(json.dumps(log,indent=2)+'\n');print(json.dumps(log));browser.close()
    server.shutdown()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=Path(tempfile.gettempdir())/'absent-bass-journal')
    check(parser.parse_args().output)

"""Play the public interface from an empty profile. Optional --capture writes review stills.
Requires playwright and Chromium. Uses a free loopback port; all assets stay local."""
import argparse
import functools
import http.server
import threading
import json
import os
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
KEY=[[(0,0),(1,1),(0,1)],[(1,0),(0,1),(1,0)],[(0,0),(1,1),(0,1)]]
IDS=['harbour','roof','moon']
SOURCES=[[1,2,0],[1,0,2],[2,0,1]]

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    args=argparse.ArgumentParser();args.add_argument('--capture',action='store_true');capture=args.parse_args().capture
    def screenshot(p,name):
        if capture:p.screenshot(path=str(ROOT/'evidence'/f'{name}.png'),full_page=name in ('desktop','mobile'))
    def fill_slot(p,idx,draft,word,source):
        p.locator(f'[data-slot="{idx}"]').click()
        p.locator(f'[data-draft="{draft}"]').click();p.locator(f'[data-word="{word}"]').click()
        p.locator('#source').select_option(str(source))
    def finish(p):
        p.locator('[data-pause]').click()
        for i in range(7):p.locator('[data-step]').click()
    def exports(p,out):
        for action in ['vtt','ledger']:
            with p.expect_download() as event:p.locator('[data-'+action+']').click()
            d=event.value;d.save_as(str(out/d.suggested_filename))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        c=browser.new_context(viewport={'width':1366,'height':907},accept_downloads=True);p=c.new_page()
        errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.locator('#stage img').wait_for()
        screenshot(p,'desktop')
        p.locator('[data-compare]').click();assert p.locator('.pair figure').count()==2;p.keyboard.press('Escape')
        p.locator('#next').focus();p.keyboard.press('Enter');expect(p.locator('#notice')).to_contain_text('请完成')
        p.locator('#source-play').click();p.locator('video').wait_for()
        p.wait_for_function("document.querySelector('video')?.readyState>=2")
        p.locator('[data-pause]').click();p.wait_for_timeout(60)
        time=p.locator('video').evaluate('(v)=>v.currentTime');p.wait_for_timeout(260);assert abs(p.locator('video').evaluate('(v)=>v.currentTime')-time)<.02
        p.locator('[data-pause]').click();p.wait_for_function("document.querySelector('.intertitle')!==null",timeout=6500)
        expect(p.locator('.intertitle')).to_contain_text('字幕卡佚失');p.locator('[data-pause]').click()
        for i in range(6):p.locator('[data-step]').click()
        expect(p.locator('#dlg-title')).to_have_text('缺卡原片放映完毕');p.locator('[data-close]').last.click()
        print('Desktop source print opened from empty profile, VP9 decoded, paused frame held, clock advanced automatically, seven-frame print ended.')
        for f,id in enumerate(IDS):
            p.locator('#film').select_option(id)
            for i,(draft,word) in enumerate(KEY[f]):fill_slot(p,i,draft,word,SOURCES[f][i])
            p.locator('#next').click();finish(p);expect(p.locator('#dlg-title')).to_have_text('原稿有据')
            if f==0:screenshot(p,'verified')
            if f==1:
                exports(p,Path(tmp));primary=json.loads((Path(tmp)/'roof-evidence.json').read_text())
                assert primary['cards'][1]['reading']==[{'frame':2,'cue':'四角布','note':'借一轴线','source':'横巷道具账'}]
                if capture:
                    (ROOT/'evidence'/'joint-ledger.json').write_text(json.dumps(primary,ensure_ascii=False,indent=2)+'\n')
                    (ROOT/'evidence'/'joint.vtt').write_text((Path(tmp)/'roof.vtt').read_text())
            p.locator('[data-next-film]').click();expect(p.locator('#film')).to_have_value(IDS[(f+1)%3]);p.locator('#film').select_option(id)
            # Hold following picture, citation and missing word fixed. Only the
            # preceding signal joined to the manuscript distinguishes this draft.
            fill_slot(p,1,1-KEY[f][1][0],KEY[f][1][1],SOURCES[f][1])
            p.locator('[data-slot="2"]').click();p.locator('#next').click();finish(p)
            expect(p.locator('#dlg-title')).to_have_text('剪接有疑')
            expect(p.locator('.warning')).to_contain_text('前镜与档案合读')
            if f==0:screenshot(p,'joint-conflict')
            p.locator('[data-proof="1"]').click();expect(p.locator('#dlg-title')).to_have_text(['双窗亮起','约定的布形','月过台口'][f])
            p.locator('[data-result]').click();p.locator(f'[data-read="{SOURCES[f][1]}"]').click()
            assert p.locator('.readings tbody tr').count()==2;p.locator('[data-result]').click()
            p.locator('[data-close]').last.click()
            # Change only the legible reading, keep the evidence document.
            fill_slot(p,1,KEY[f][1][0],1-KEY[f][1][1],SOURCES[f][1])
            p.locator('[data-slot="2"]').click();p.locator('#next').click();finish(p)
            expect(p.locator('#dlg-title')).to_have_text('剪接有疑');p.locator('[data-proof="2"]').click()
            assert p.locator('#proof').is_visible();p.locator('[data-result]').click()
            p.locator(f'[data-read="{SOURCES[f][1]}"]').click();expect(p.locator('.document')).to_be_visible();p.locator('[data-result]').click()
            p.locator('[data-close]').last.click();p.locator('[data-slot="1"]').click();p.locator('[data-mode="new"]').click()
            custom='等一等，远岸还有一盏灯。' if f==0 else '等一等。\n远岸还有 <灯> & 人。'
            p.locator('#custom').fill(custom)
            p.reload();expect(p.locator('#film')).to_have_value(id);p.locator('[data-slot="1"]').click();expect(p.locator('#custom')).to_contain_text('远岸还有')
            p.locator('[data-slot="2"]').click();p.locator('#next').click();p.locator('[data-pause]').click()
            for i in range(3):p.locator('[data-step]').click()
            expect(p.locator('.intertitle small')).to_have_text('修复者补写 · 再创作')
            if f==0:screenshot(p,'screening-card')
            for i in range(4):p.locator('[data-step]').click()
            expect(p.locator('#dlg-title')).to_have_text('诚实补写');exports(p,Path(tmp))
            report=json.loads((Path(tmp)/(id+'-evidence.json')).read_text())
            vtt=(Path(tmp)/(id+'.vtt')).read_text()
            assert report['cards'][1]['source'] is None and report['cards'][1]['mode']=='new'
            assert vtt.count(' --> ')==3 and ('等一等，远岸还有一盏灯。' if f==0 else '等一等。 远岸还有 &lt;灯&gt; &amp; 人。') in vtt and '〔修复者补写 · 再创作〕' in vtt
            if f==0 and capture:
                (ROOT/'evidence'/'example.vtt').write_text(vtt)
                (ROOT/'evidence'/'example-ledger.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            p.locator('[data-replay]').click();expect(p.locator('.play-info')).to_contain_text('1 / 7');p.keyboard.press('Escape')
            print(f'{id}: three public endings, prior/table-only ambiguity and following-word conflict separately traced to exact frame/document, custom credit in projector/VTT/JSON, reopen, replay and Escape passed.')
        m=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        p=m.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);screenshot(p,'mobile')
        assert p.evaluate('document.documentElement.scrollWidth === innerWidth')
        p.locator('#inspect').tap();p.wait_for_function("document.querySelector('#proof')?.getContext('2d').getImageData(360,150,1,1).data[3]===255")
        p.locator('[data-close]').last.tap()
        p.locator('#docs').tap();assert p.locator('[data-cite]').count()==0;p.keyboard.press('Escape')
        p.locator('[data-docs]').tap();p.locator('[data-document="1"]').tap();p.locator('[data-cite]').tap()
        p.locator('[data-slot="1"]').tap();p.locator('[data-docs]').tap();p.locator('[data-document="2"]').tap()
        expect(p.locator('.readings')).to_contain_text('到岸收运费');screenshot(p,'mobile-archive')
        p.locator('[data-doc-pair]').tap();expect(p.locator('.pair')).to_contain_text('双窗亮起');p.locator('[data-back-doc]').tap()
        expect(p.locator('.readings')).to_contain_text('到岸收运费');p.locator('[data-cite]').tap()
        expect(p.locator('#source')).to_have_value('2')
        for i,(draft,word) in enumerate(KEY[0]):
            p.locator(f'[data-slot="{i}"]').tap();p.locator(f'[data-draft="{draft}"]').tap();p.locator(f'[data-word="{word}"]').tap()
            if i:p.locator('#source').select_option(str(SOURCES[0][i]))
        p.locator('#next').tap();assert p.locator('video').count()==0
        finish(p);expect(p.locator('#dlg-title')).to_have_text('原稿有据');screenshot(p,'mobile-result')
        p.locator('[data-next-film]').tap();expect(p.locator('#title')).to_have_text('天台的回信')
        assert not errors,errors
        print('390×844 touch: compared archival table / prior & following shots / same archival table without leaving card; browsed shelf, cited document, advanced directly to named next film, completed three slots, reduced-motion projection and verdict; no width overflow or script errors.')
        browser.close();server.shutdown()
if __name__=='__main__':main()

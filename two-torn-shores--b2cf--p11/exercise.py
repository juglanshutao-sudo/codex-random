"""Run the UI through Chromium, take screenshots, and verify the actual downloadable plates."""
import argparse
import hashlib
import json
import shutil
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parent


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def grab(page,button,target):
    with page.expect_download() as download:
        page.locator('#'+button).click()
    download.value.save_as(target)


def drag(page,x=.46,end=1):
    box=page.locator('#stage').bounding_box()
    def xy(xx,yy):
        return (box['x']+(76+1000*xx)*box['width']/1152,box['y']+(32+599*yy)*box['height']/664)
    page.mouse.move(*xy(x,0));page.mouse.down()
    for p in ((x+.02,.2),(x-.09,.52),(x+.11,end)):
        page.mouse.move(*xy(*p),steps=7)
    page.mouse.up()


def main(out):
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    report={}
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            binary=shutil.which('chromium') or shutil.which('google-chrome')
            browser=pw.chromium.launch(executable_path=binary,args=['--no-sandbox'])
            report['browser']=browser.version
            pg=browser.new_page(viewport={'width':1360,'height':900},device_scale_factor=1)
            errors=[]
            pg.on('pageerror',lambda e: errors.append(str(e)))
            url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
            pg.goto(url);expect(pg.locator('#straight')).to_be_enabled()
            pg.screenshot(path=out/'desktop-intact.png')
            drag(pg,end=.6);expect(pg.locator('#status')).to_contain_text('页底')
            expect(pg.locator('#west')).to_be_disabled()
            drag(pg);expect(pg.locator('#status')).to_contain_text('岸')
            pg.wait_for_timeout(950)
            assert pg.locator('#gap').input_value()=='65'
            recipe=Path(tmp)/'hand.json'
            grab(pg,'recipe',recipe)
            hand=json.loads(recipe.read_text());assert len(hand['anchors'])>=3 and hand['anchors'][-1][1]==1
            pg.reload();expect(pg.locator('#status')).to_contain_text('上次')
            assert pg.locator('#gap').input_value()=='65'
            pg.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
            expect(pg.locator('#status')).to_contain_text('格式有误')
            pg.locator('#seed').fill('-1');pg.locator('#apply').click()
            expect(pg.locator('#status')).to_contain_text('整数')
            pg.locator('#seed').fill('38184');pg.locator('#apply').click()
            expect(pg.locator('#status')).to_contain_text('更新')
            pg.locator('#gap').focus();pg.keyboard.press('Home');assert pg.locator('#gap').input_value()=='0'
            expect(pg.locator('#status')).to_contain_text('完整')
            pg.locator('#replay').click();expect(pg.locator('#status')).to_contain_text('岸',timeout=4000)
            eq={}
            for scene in ['departure','missed','home']:
                pg.locator('[data-scene="'+scene+'"]').click()
                for tool in ['straight','bend']:
                    prefix=scene+'-'+tool
                    pg.locator('#'+tool).click()
                    pg.wait_for_timeout(930)
                    if scene=='departure' and tool=='bend':
                        pg.evaluate('window.scrollTo(0,0)');pg.screenshot(path=out/'desktop-torn.png')
                    grab(pg,'recipe',out/(prefix+'.json'))
                    poster=out/(prefix+'.png');grab(pg,'poster',poster)
                    d=hashlib.sha256(poster.read_bytes()).hexdigest()
                    left=Path(tmp)/(prefix+'-west.png');right=Path(tmp)/(prefix+'-east.png')
                    grab(pg,'west',left);grab(pg,'east',right)
                    orig=np.asarray(Image.open(ROOT/'plates'/f'{scene}.png').convert('RGBA'))
                    halves=[np.asarray(Image.open(f).convert('RGBA')).astype('uint16') for f in (left,right)]
                    assert np.all(halves[0]+halves[1]==orig) and not np.any(halves[0][:,:,3]*halves[1][:,:,3])
                    if scene=='departure' and tool=='bend':
                        shutil.copy(left,out/'departure-bend-west.png');shutil.copy(right,out/'departure-bend-east.png')
                    pg.locator('#reset').click()
                    expect(pg.locator('#poster')).to_be_disabled()
                    pg.locator('#file').set_input_files(out/(prefix+'.json'))
                    expect(pg.locator('#status')).to_contain_text('已读入')
                    again=Path(tmp)/'again.png';grab(pg,'poster',again)
                    assert hashlib.sha256(again.read_bytes()).hexdigest()==d
                    eq[prefix]={'poster_sha256':d,'complementary_pixels':1000*600}
            report['editions']=eq
            mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
                                       device_scale_factor=1,reduced_motion='reduce')
            mp=mobile.new_page();mp.goto(url);mp.locator('[data-scene="home"]').tap()
            expect(mp.locator('#straight')).to_be_enabled()
            mp.screenshot(path=out/'mobile-intact.png')
            # A captured physical touch pointer, including a turn, across the whole paper.
            box=mp.locator('#stage').bounding_box();cdp=mobile.new_cdp_session(mp)
            def touch(x,y):
                return {'x':box['x']+(76+1000*x)*box['width']/1152,'y':box['y']+(32+599*y)*box['height']/664}
            cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[touch(.58,0)]})
            for x,y in ((.58,.21),(.50,.42),(.48,.70),(.57,1)):
                cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[touch(x,y)]})
            cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            expect(mp.locator('#east')).to_be_enabled()
            assert mp.evaluate('document.documentElement.scrollWidth===innerWidth')
            mp.screenshot(path=out/'mobile-torn.png')
            report.update(hand_anchors=len(hand['anchors']),desktop=[1360,900],mobile=[390,844],
              touch_tear=True,invalid_file_preserved=True,errors=errors)
            assert not errors
            browser.close()
    finally:server.shutdown();server.server_close()
    (out/'result.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    main(parser.parse_args().out)

"""Check narrative claims against transparent PNGs actually downloaded from the current UI."""
import argparse
import json
import shutil
import tempfile
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright, expect

from exercise import ROOT, Quiet, grab


def cases():
    crossing=json.loads((ROOT/'evidence/v2/ship-crossing.json').read_text())
    yield 'ship-crossing',crossing,'both'
    for scene,center in [('departure',.505),('missed',.232),('home',.751)]:
        for side,x in [('west',.92),('east',.08),('both',center)]:
            yield scene+'-'+side,dict(crossing,scene=scene,anchors=[[x,0],[x,1]]),side
    yield 'flag-empty-corner',dict(crossing,anchors=[[.27,0],[.40,305/599],[.41,323/599],[.26,350/599],[.26,1]]),'east'


def main(out):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    out.mkdir(parents=True,exist_ok=True)
    records={}
    try:
        with sync_playwright() as pw,tempfile.TemporaryDirectory() as temp:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
            pg=browser.new_page(viewport={'width':1360,'height':900},reduced_motion='reduce')
            pg.goto('http://127.0.0.1:'+str(server.server_port))
            for name,recipe,expected in cases():
                pg.locator('#file').set_input_files({'name':name+'.json','mimeType':'application/json','buffer':json.dumps(recipe).encode()})
                expect(pg.locator('#status')).to_contain_text('已读入')
                text=pg.locator('#status').inner_text()
                phrase={'west':'留在左岸','east':'随右岸','both':'分给了两岸'}[expected]
                assert phrase in text,(name,text)
                layers={}
                for side in ['west','east']:
                    file=Path(temp)/f'{side}.png'
                    grab(pg,side,file)
                    layers[side]=np.asarray(Image.open(file).convert('RGBA'))
                scene=recipe['scene']
                mask=np.asarray(Image.open(ROOT/'plates'/f'{scene}-subject.png')).astype(bool)
                source=np.asarray(Image.open(ROOT/'plates'/f'{scene}.png').convert('RGBA'))
                assert np.array_equal(layers['west'].astype('uint16')+layers['east'],source)
                west,east=[int(np.count_nonzero(r[:,:,3][mask])) for r in layers.values()]
                assert west+east==mask.sum()
                actual='east' if not west else 'west' if not east else 'both'
                assert actual==expected,(name,actual)
                ys,xs=np.where(mask)
                west_bbox=layers['west'][ys.min():ys.max()+1,xs.min():xs.max()+1,3]
                record=dict(west=west,east=east,claim=text,west_bbox_pixels=int(np.count_nonzero(west_bbox)))
                if name=='flag-empty-corner':
                    assert record['west_bbox_pixels']>0 and west==0
                if name=='ship-crossing':
                    for x,side in [(505,'west'),(642,'east')]:
                        assert mask[400,x] and np.array_equal(layers[side][400,x],source[400,x])
                    record['row400_505_642']=['west','east']
                    pg.locator('#file').set_input_files(ROOT/'evidence/v2/ship-crossing.json')
                    expect(pg.locator('#status')).to_contain_text('分给了两岸')
                    pg.evaluate('window.scrollTo(0,0)');pg.screenshot(path=out/'crossing-fixed.png')
                    pg.locator('#gap').focus();pg.keyboard.press('Home')
                    expect(pg.locator('#status')).to_contain_text('完整')
                    file=Path(temp)/'closed.png';grab(pg,'poster',file)
                    assert np.array_equal(np.asarray(Image.open(file).convert('RGBA'))[32:632,76:1076],source)
                records[name]=record
            browser.close()
    finally:server.shutdown();server.server_close()
    (out/'subject-results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    main(p.parse_args().out)

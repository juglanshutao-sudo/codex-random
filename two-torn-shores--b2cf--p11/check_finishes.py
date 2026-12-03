"""Print comparison in the browser, including byte-exact playback of an archived V1 score."""
import argparse
import hashlib
import json
import shutil
import tempfile
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright, expect

from exercise import ROOT, Quiet, grab


def main(out):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    out.mkdir(parents=True,exist_ok=True)
    names=['V1   Original short pulp','V3   Along the grain','V3   A second sheet']
    proofs=[];records=[]
    try:
        with sync_playwright() as pw,tempfile.TemporaryDirectory() as temp:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
            pg=browser.new_page(reduced_motion='reduce')
            pg.goto('http://127.0.0.1:'+str(server.server_port))
            pg.locator('#file').set_input_files(ROOT/'evidence/v1/home-bend.json')
            expect(pg.locator('#status')).to_contain_text('已读入')
            assert pg.locator('#finish').input_value()=='pulp/1'
            for i in range(3):
                if i==1:pg.locator('#finish').select_option('fiber/3')
                if i==2:
                    pg.locator('#seed').fill('318');pg.locator('#apply').click()
                score=out/f'grain-{i}.json';grab(pg,'recipe',score)
                recipe=json.loads(score.read_text())
                if i>0:
                    first=json.loads((out/'grain-0.json').read_text())
                    assert recipe['anchors']==first['anchors'] and recipe['gap']==first['gap']
                poster=Path(temp)/f'{i}.png';grab(pg,'poster',poster)
                digest=hashlib.sha256(poster.read_bytes()).hexdigest()
                if i==0:assert digest==hashlib.sha256((ROOT/'evidence/v1/home-bend.png').read_bytes()).hexdigest()
                pg.locator('#file').set_input_files(score)
                expect(pg.locator('#status')).to_contain_text('已读入')
                replay=Path(temp)/'replay.png';grab(pg,'poster',replay)
                assert digest==hashlib.sha256(replay.read_bytes()).hexdigest()
                with Image.open(poster) as im:
                    proofs.append(im.convert('RGB').crop((553,295,759,494)))
                records.append(dict(seed=recipe['seed'],finish=recipe['finish'],sha256=digest))
            browser.close()
    finally:server.shutdown();server.server_close()
    for name,a,b in [('finish_pixels',proofs[0],proofs[1]),('stock_pixels',proofs[1],proofs[2])]:
        records[-1][name]=int(np.any(np.asarray(a)!=np.asarray(b),axis=2).sum())
        assert records[-1][name]>200
    sheet=Image.new('RGB',(1292,505),'#f3efe4');d=ImageDraw.Draw(sheet)
    head=ImageFont.load_default(21);small=ImageFont.load_default(16)
    for i,p in enumerate(proofs):
        x=16+i*426
        d.text((x,9),names[i],fill='#253e3c',font=head)
        d.text((x,39),f"PL.03   /   seed {records[i]['seed']}   /   2x",fill='#975037',font=small)
        sheet.paste(p.resize((412,398),Image.Resampling.NEAREST),(x,68))
    d.text((16,476),'Same return voyage, same hand.   Detail at (553, 295) in the mounted print.',fill='#253e3c',font=small)
    sheet.save(out/'grain-comparison.png')
    (out/'grain-results.json').write_text(json.dumps(records,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)

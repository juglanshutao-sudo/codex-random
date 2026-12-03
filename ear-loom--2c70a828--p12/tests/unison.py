"""Inspect the all-A4 edge case at touch size and export a real solo WAV."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
import argparse
from array import array
import json
from pathlib import Path
import shutil
import sys
import tempfile
import wave
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def inspect(patched, capture):
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as temp:
        Thread(target=server.serve_forever, daemon=True).start()
        chrome=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=chrome.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        page.goto(f'http://127.0.0.1:{server.server_port}')
        for i in range(8):
            page.locator('#beatButtons button').nth(i).tap()
            for voice in ['a','b']:
                page.locator('#'+voice).select_option('69')
        if capture:
            page.locator('.score').screenshot(path=capture/'unison.png')
        result={
            'rings':page.locator('#chart circle[stroke]').count(),
            'diamonds':page.locator('#chart rect[transform]').count(),
            'labels':page.locator('#chart text.pitchlabel').all_text_contents(),
            'solo':{}
        }
        if patched:
            assert result['rings']==result['diamonds']==8 and result['labels']==['A4']*16
        for ear, title, silent in [('left','左耳独奏','右耳静音'),('right','右耳独奏','左耳静音')]:
            page.get_by_role('button',name=title).tap()
            legend=''.join(page.locator('.legend').inner_text().split())
            if capture and ear=='right':
                page.locator('.score').screenshot(path=capture/'right-solo.png')
            with page.expect_download() as dl:
                page.locator('#downloadWav').tap()
            output=Path(temp)/f'{ear}.wav'
            dl.value.save_as(output)
            with wave.open(str(output),'rb') as reader:
                assert reader.getparams()[:4]==(2,2,24000,48000)
                data=array('h',reader.readframes(reader.getnframes()))
                if sys.byteorder!='little':data.byteswap()
            peaks=[max(map(abs,data[i::2])) for i in range(2)]
            assert peaks==([6500,0] if ear=='left' else [0,6500])
            if patched:assert silent in legend
            result['solo'][ear]={'legend':legend,'peaks':peaks}
        chrome.close()
        server.shutdown()
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--capture',type=Path)
    args=parser.parse_args()
    if args.capture:args.capture.mkdir(parents=True,exist_ok=True)
    print(json.dumps(inspect(not args.baseline,args.capture),ensure_ascii=False,indent=2))

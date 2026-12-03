"""Use the visible comparison and export controls, then decode every GIF frame with FFmpeg."""
import argparse
import functools
import hashlib
import json
import shutil
import subprocess
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_check import ROOT, Quiet, capture, download

def verify_gif(path, source, start, end, fps):
    metadata=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'stream=codec_name,width,height,nb_frames,duration','-of','json',str(path)]))['streams'][0]
    decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-fps_mode','passthrough',
        '-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    frames=np.frombuffer(decoded,dtype=np.uint8).reshape(-1,108,192,3)
    assert (len(frames),metadata['codec_name'])==(end-start,'gif')
    distortion=np.abs(frames.astype(np.int16)-source[start:end].astype(np.int16))
    # One fixed ink/paper palette. Reading each descriptor also checks cumulative centisecond timing.
    movie=Image.open(path)
    delays=[]
    for i in range(movie.n_frames):
        movie.seek(i);delays.append(movie.info['duration'])
    target=round((end-start)*100/fps)*10
    assert sum(delays)==target and abs(float(metadata['duration'])*1000-target)<10.1
    assert distortion.max()<=4 and distortion.mean()<.6
    return dict(metadata=metadata,decoded_frames=len(frames),duration_ms=sum(delays),unique_delays_ms=sorted(set(delays)),
                max_channel_error=int(distortion.max()),mean_channel_error=round(float(distortion.mean()),5),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT)) as server,sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        url=f'http://127.0.0.1:{server.server_port}/'
        page.goto(url);page.wait_for_function("document.querySelector('#status').textContent.startsWith('Scene open')")
        page.locator('#shots button').nth(1).click()
        page.locator('.compare summary').click();page.locator('#hold').click()
        page.locator('#scrub').focus()
        for _ in range(23):page.locator('#scrub').press('ArrowRight')
        report=page.locator('#comparison').inner_text();assert '0 changed pins' in report and '049 · right 072' in report
        recorded=capture(page);page.locator('#match').select_option('matched');matched=capture(page)
        assert recorded!=matched
        page.locator('#clear').click();same_exposure=capture(page)==matched;assert same_exposure
        # Hold this exposure and edit the live, right side at the same frame.
        page.locator('#hold').click()
        page.locator('#size').focus();page.locator('#size').press('End')
        box=page.locator('#plate').bounding_box()
        x=box['x']+.74*box['width'];y=box['y']+.47*box['height']
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+25,y+17,steps=6);page.mouse.up()
        changed=page.locator('#comparison').inner_text()
        assert '· 0 changed pins' not in changed
        page.locator('#lamp').focus();page.locator('#lamp').press('End')
        combined=page.locator('#comparison').inner_text()
        assert '+70° / +70°' in combined
        page.locator('#match').select_option('recorded')
        assert '/ +70°' in page.locator('#comparison').inner_text()
        page.screenshot(path=out/'v3-desktop.png',full_page=True)
        # Export while inspecting height and while the reference still occupies half the UI.
        page.locator('#height').click()
        scene_file=out/'workprint-scene.json';download(page,'#save',scene_file)
        page.locator('#range').select_option('shot');download(page,'#gif',out/'shutter-take.gif')
        page.locator('#range').select_option('film');download(page,'#gif',out/'edited-film.gif')
        # The pages remain usable after the workprint has completed.
        page.locator('#clear').click();assert page.locator('#clear').is_disabled()
        mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
        mobile.goto(url);mobile.wait_for_function("document.querySelector('#status').textContent.startsWith('Scene open')")
        mobile.locator('#shots button').nth(2).tap();mobile.locator('.compare summary').tap()
        mobile.locator('#hold').tap();mobile.locator('#plate').tap(position={'x':240,'y':80})
        mobile.locator('#match').select_option('matched')
        mobile.locator('#range').select_option('shot')
        mobile.screenshot(path=out/'v3-mobile.png',full_page=True)
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        assert not errors
        browser.close();server.shutdown()
    raw=subprocess.check_output(['node',str(ROOT/'tools/film.cjs'),str(scene_file)])
    original=subprocess.check_output(['node',str(ROOT/'tools/film.cjs')])
    source=np.frombuffer(raw,dtype=np.uint8).reshape(-1,108,192,3)
    root=np.frombuffer(original,dtype=np.uint8).reshape(source.shape)
    stats=dict(lamp_only=report,matched_same_relief_equals_full=same_exposure,relief_only=changed,
        combined_at_matched_lamp=combined,live_frame_changed_pixels=int(np.any(source[71]!=root[71],axis=2).sum()),
        shot=verify_gif(out/'shutter-take.gif',source,48,96,12),
        full=verify_gif(out/'edited-film.gif',source,0,144,12),mobile_width=390,page_errors=errors)
    assert stats['live_frame_changed_pixels']>100
    (out/'v3-result.json').write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps(stats,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('out',type=Path);main(parser.parse_args().out)

"""Play the local movie to its end at 1x in Chromium; optionally capture stills."""
import argparse
import base64
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--stills',type=Path)
parser.add_argument('--out',type=Path,default=Path('evidence/playback.json'))
args=parser.parse_args()
if args.stills:
    args.stills.mkdir(parents=True,exist_ok=True)
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':850,'height':520})
    encoded=base64.b64encode(Path('film/room-seven.mp4').read_bytes()).decode()
    page.set_content('<body style="margin:0;background:#111"><video width="768" height="432"></video></body>')
    page.evaluate('b=>{const bytes=Uint8Array.from(atob(b),ch=>ch.charCodeAt(0));document.querySelector("video").src=URL.createObjectURL(new Blob([bytes],{type:"video/mp4"}))}',encoded)
    v=page.locator('video')
    v.wait_for()
    v.evaluate('(v)=>{v.controls=false;v.currentTime=0;v.playbackRate=1;return v.play()}')
    samples=[]
    for target in (3.4,6.5,8.8,12,14.3,18.6,20.70,22.16,22.70,23.22,24.05,25.80,29.1):
        page.wait_for_function('(target)=>document.querySelector("video").currentTime>=target',arg=target,timeout=13000)
        samples.append(v.evaluate('(v)=>({time:v.currentTime,rate:v.playbackRate,frames:v.getVideoPlaybackQuality().totalVideoFrames,dropped:v.getVideoPlaybackQuality().droppedVideoFrames,paused:v.paused})'))
        if args.stills:
            v.screenshot(path=args.stills/f'play-{len(samples):02}.png')
    page.wait_for_function('document.querySelector("video").ended',timeout=6000)
    report={'transport':'local MP4 bytes in Chromium Blob, no HTTP','native_controls_hidden_for_review':True,'samples':samples,'ended':True}
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(samples[-1])
    browser.close()

"""Optional playback audit. Requires Python Playwright and a Chromium build with H.264."""
from io import BytesIO
from pathlib import Path
import argparse
import base64
import json
from PIL import Image
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--movie',type=Path,default=root/'film/three-nods.mp4');p.add_argument('--out',type=Path,default=root/'evidence/v3')
p.add_argument('--times',nargs='+',type=float,default=[1.2,5.2,7.3,8.9,10.4,11.7,15,17.3,20.6,23.4,26.3,28.9,30.5,33.4,35.4,37.8])
args=p.parse_args()
with sync_playwright() as play:
    browser=play.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':976,'height':549})
    media=base64.b64encode(args.movie.read_bytes()).decode('ascii')
    page.set_content('<video src="data:video/mp4;base64,'+media+'"></video>')
    width,height=page.locator('video').evaluate('v=>[v.videoWidth,v.videoHeight]')
    if width and height: page.set_viewport_size({'width':width,'height':height})
    else: raise RuntimeError('missing video metadata')
    page.locator('video').evaluate("""v => {v.controls=false;v.muted=true;v.playbackRate=1.5;document.body.style.margin='0';v.style.cssText='width:100vw;height:100vh;position:fixed;inset:0';return v.play()}""")
    rows=(len(args.times)+2)//3
    thumb=(360,round(360*height/width))
    sheet=Image.new('RGB',(3*thumb[0],rows*thumb[1]))
    times=[]
    for i,t in enumerate(args.times):
        page.wait_for_function('t=>document.querySelector("video").currentTime>=t',arg=t)
        times.append(round(page.locator('video').evaluate('v=>v.currentTime'),3))
        shot=Image.open(BytesIO(page.screenshot())).convert('RGB').resize(thumb)
        sheet.paste(shot,(i%3*thumb[0],i//3*thumb[1]))
    page.wait_for_function('()=>document.querySelector("video").ended')
    data=page.locator('video').evaluate('v=>({duration:v.duration,ended:v.ended,decoded:v.getVideoPlaybackQuality().totalVideoFrames,width:v.videoWidth,height:v.videoHeight,error:v.error?.message||null})')
    print(json.dumps({'player':'Chromium '+browser.version,'observed_sec':times,**data},indent=2))
    sheet.save(args.out/'player-observations.jpg',quality=91)
    browser.close()

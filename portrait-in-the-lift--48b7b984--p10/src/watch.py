"""Optional playback audit. Requires Python Playwright and a Chromium build with H.264."""
from io import BytesIO
from pathlib import Path
import argparse
import base64
import json
from PIL import Image
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--movie',type=Path,default=root/'film/three-nods.mp4');p.add_argument('--out',type=Path,default=root/'evidence/v1')
p.add_argument('--times',nargs='+',type=float,default=[1.2,5.4,7.9,10.8,14,16.4,19,23,25.1,29.3,32.6,35.7])
args=p.parse_args()
with sync_playwright() as play:
    browser=play.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':800,'height':450})
    media=base64.b64encode(args.movie.read_bytes()).decode('ascii')
    page.set_content('<video src="data:video/mp4;base64,'+media+'"></video>')
    page.locator('video').evaluate("""v => {v.controls=false;v.muted=true;v.playbackRate=1.5;document.body.style.margin='0';v.style.cssText='width:800px;height:450px;position:fixed;inset:0';return v.play()}""")
    rows=(len(args.times)+2)//3
    sheet=Image.new('RGB',(900,rows*169))
    times=[]
    for i,t in enumerate(args.times):
        page.wait_for_function('t=>document.querySelector("video").currentTime>=t',arg=t)
        times.append(round(page.locator('video').evaluate('v=>v.currentTime'),3))
        shot=Image.open(BytesIO(page.screenshot())).convert('RGB').resize((300,169))
        sheet.paste(shot,(i%3*300,i//3*169))
    page.wait_for_function('()=>document.querySelector("video").ended')
    data=page.locator('video').evaluate('v=>({duration:v.duration,ended:v.ended,decoded:v.getVideoPlaybackQuality().totalVideoFrames,width:v.videoWidth,height:v.videoHeight,error:v.error?.message||null})')
    print(json.dumps({'player':'Chromium '+browser.version,'observed_sec':times,**data},indent=2))
    sheet.save(args.out/'player-observations.jpg',quality=91)
    browser.close()

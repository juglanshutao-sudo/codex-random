"""Watch the native Chromium video element at 1× and sample its live decoded canvas."""
import argparse, base64, io, json, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from motion import ROOT

MOVIE=ROOT/'output/the-round-shift-v2.mp4'
OUT=ROOT/'evidence/v2'
SCRIPT="""async ({wanted, width, height}) => {
 const v=document.querySelector('video'); v.muted=true; v.playbackRate=1;
 v.style.width=width+'px';v.style.height=height+'px';
 const seen=[], c=document.createElement('canvas'); c.width=width;c.height=height;
 const start=performance.now();
 await new Promise((resolve,reject)=>{
    v.addEventListener('error',()=>reject(Error(v.error.message)),{once:true});
    v.addEventListener('ended',resolve,{once:true});
    function pulse(now,m) {
       if(wanted.length && m.mediaTime>=wanted[0]){
          c.getContext('2d').drawImage(v,0,0,width,height);
          seen.push({target:wanted.shift(),media:m.mediaTime,wall:(now-start)/1000,image:c.toDataURL('image/jpeg',.88)});
       } 
       if(!v.ended)v.requestVideoFrameCallback(pulse);
    }
    v.requestVideoFrameCallback(pulse); v.play().catch(reject);
 });
 return {ended:v.ended,rate:v.playbackRate,seconds:v.currentTime,wallSeconds:(performance.now()-start)/1000,
         display:[v.getBoundingClientRect().width,v.getBoundingClientRect().height],
         totalVideoFrames:v.getVideoPlaybackQuality().totalVideoFrames,
         droppedFrames:v.getVideoPlaybackQuality().droppedVideoFrames,seen};
}"""

class LocalMovieHandler(SimpleHTTPRequestHandler):
    def copyfile(self, source, target):
        try:
            super().copyfile(source,target)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Chromium can close its initial metadata request early.


def main(study=False):
    movie=ROOT/'output/motion-study.mp4' if study else MOVIE
    out=ROOT/'evidence/v3' if study else OUT
    duration=24 if study else 56
    width,height=(320,569) if study else (320,180)
    wanted=[1,2.9,3.02,8.9,9.02,14.9,15.02,22] if study else [2,11.90,12.02,18,24.90,25.02,30,37.90,38.02,43,50,55.6]
    handler=partial(LocalMovieHandler,directory=str(movie.parent))
    with ThreadingHTTPServer(('127.0.0.1',7412),handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page(viewport={'width':width,'height':height})
        page.goto('http://127.0.0.1:7412/'+movie.name)
        data=page.evaluate(SCRIPT,{'wanted':wanted,'width':width,'height':height})
        data['browser']=browser.version; browser.close();server.shutdown()
    assert data['ended'] and data['rate']==1 and data['seconds']==duration
    assert len(data['seen'])==len(wanted) and data['display']==[width,height]
    cols=4 if study else 3
    cell_w,cell_h=(180,320) if study else (320,180)
    rows=(len(wanted)+cols-1)//cols
    sheet=Image.new('RGB',(cols*cell_w,rows*(cell_h+25)),'#192535')
    draw=ImageDraw.Draw(sheet)
    for i,shot in enumerate(data['seen']):
        im=Image.open(io.BytesIO(base64.b64decode(shot.pop('image').split(',')[1])))
        x=i%cols*cell_w;y=i//cols*(cell_h+25)
        sheet.paste(im.resize((cell_w,cell_h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+8,y+cell_h+7),f"PLAYBACK 1x   {shot['media']:06.3f} s",fill='#ddc7a4')
    sheet.save(out/'playback-contacts.jpg',quality=91)
    (out/'playback.json').write_text(json.dumps(data,indent=2)+'\n')
    print(f"Playback ended at {data['seconds']}s; wall time {data['wallSeconds']:.2f}s; {data['droppedFrames']} dropped.")

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--study',action='store_true')
    main(parser.parse_args().study)

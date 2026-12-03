"""Watch the native Chromium video element at 1× and sample its live decoded canvas."""
import base64, io, json, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from motion import ROOT

MOVIE=ROOT/'output/the-round-shift.mp4'
OUT=ROOT/'evidence/v1'
SCRIPT="""async () => {
 const v=document.querySelector('video'); v.muted=true; v.playbackRate=1;
 const wanted=[2,11.90,12.02,18,24.90,25.02,30,37.90,38.02,43,50,55.6];
 const seen=[], c=document.createElement('canvas'); c.width=320;c.height=180;
 const start=performance.now();
 await new Promise((resolve,reject)=>{
    v.addEventListener('error',()=>reject(Error(v.error.message)),{once:true});
    v.addEventListener('ended',resolve,{once:true});
    function pulse(now,m) {
       if(wanted.length && m.mediaTime>=wanted[0]){
          c.getContext('2d').drawImage(v,0,0,320,180);
          seen.push({target:wanted.shift(),media:m.mediaTime,wall:(now-start)/1000,image:c.toDataURL('image/jpeg',.88)});
       } 
       if(!v.ended)v.requestVideoFrameCallback(pulse);
    }
    v.requestVideoFrameCallback(pulse); v.play().catch(reject);
 });
 return {ended:v.ended,rate:v.playbackRate,seconds:v.currentTime,wallSeconds:(performance.now()-start)/1000,
         totalVideoFrames:v.getVideoPlaybackQuality().totalVideoFrames,
         droppedFrames:v.getVideoPlaybackQuality().droppedVideoFrames,seen};
}"""

class LocalMovieHandler(SimpleHTTPRequestHandler):
    def copyfile(self, source, target):
        try:
            super().copyfile(source,target)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Chromium can close its initial metadata request early.


def main():
    handler=partial(LocalMovieHandler,directory=str(MOVIE.parent))
    with ThreadingHTTPServer(('127.0.0.1',7412),handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page()
        page.goto('http://127.0.0.1:7412/'+MOVIE.name)
        data=page.evaluate(SCRIPT)
        data['browser']=browser.version; browser.close();server.shutdown()
    assert data['ended'] and data['rate']==1 and data['seconds']==56
    assert len(data['seen'])==12
    sheet=Image.new('RGB',(960,820),'#192535')
    draw=ImageDraw.Draw(sheet)
    for i,shot in enumerate(data['seen']):
        im=Image.open(io.BytesIO(base64.b64decode(shot.pop('image').split(',')[1])))
        x=i%3*320;y=i//3*205
        sheet.paste(im,(x,y))
        draw.text((x+8,y+187),f"PLAYBACK 1x   {shot['media']:06.3f} s",fill='#ddc7a4')
    sheet.save(OUT/'playback-contacts.jpg',quality=91)
    (OUT/'playback.json').write_text(json.dumps(data,indent=2)+'\n')
    print(f"Playback ended at {data['seconds']}s; wall time {data['wallSeconds']:.2f}s; {data['droppedFrames']} dropped.")

if __name__=='__main__':main()

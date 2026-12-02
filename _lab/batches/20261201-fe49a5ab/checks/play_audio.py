import contextlib,json,sys,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
clip=Path(sys.argv[1]).read_bytes()
class Player(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/audio.wav':
            data,kind=clip,'audio/wav'
        else:
            data,kind=b'<audio controls src="/audio.wav"></audio>','text/html'
        self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),Player) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page()
    page.goto(f'http://127.0.0.1:{server.server_port}')
    measured=page.evaluate('''async () => {
      const audio=document.querySelector('audio'), ctx=new AudioContext(), meter=ctx.createAnalyser();
      ctx.createMediaElementSource(audio).connect(meter); meter.connect(ctx.destination);
      const data=new Float32Array(meter.fftSize);
      await ctx.resume(); await audio.play();
      let peak=0,observations=0;
      while(!audio.ended && observations < 300) {
        await new Promise(r=>setTimeout(r,15));
        meter.getFloatTimeDomainData(data); for(const s of data) peak=Math.max(peak,Math.abs(s)); observations++;
      }
      return {ended:audio.ended,currentTime:audio.currentTime,duration:audio.duration,webAudioPeak:peak,observations,contextRate:ctx.sampleRate}
    }''')
    print(json.dumps({'browser':browser.version,**measured},indent=2))
    assert measured['ended'] and measured['duration']>1 and measured['webAudioPeak']>.01
    browser.close()

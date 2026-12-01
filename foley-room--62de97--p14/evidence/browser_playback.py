from playwright.sync_api import sync_playwright
from pathlib import Path
import base64
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
 page=b.new_page()
 for f in sorted(Path('evidence').glob('*/master.wav')):
  raw=base64.b64encode(f.read_bytes()).decode()
  result=page.evaluate('''async raw => {
  const ac=new AudioContext(); const bytes=Uint8Array.from(atob(raw),c=>c.charCodeAt(0));
  const data=await ac.decodeAudioData(bytes.buffer); const s=ac.createBufferSource(); s.buffer=data;
  const analyser=ac.createAnalyser(); s.connect(analyser); analyser.connect(ac.destination);
  let peak=0; const array=new Float32Array(analyser.fftSize); const ended=new Promise(ok=>s.onended=ok);
  await ac.resume(); s.start(); const timer=setInterval(()=>{analyser.getFloatTimeDomainData(array);peak=Math.max(peak,...array.map(Math.abs))},30);
  await ended; clearInterval(timer); const out={duration:data.duration,channels:data.numberOfChannels,device_context:ac.state,playheadSeconds:ac.currentTime,peak};await ac.close();return out
  }''',raw)
  print(f,result,flush=True)
 b.close()

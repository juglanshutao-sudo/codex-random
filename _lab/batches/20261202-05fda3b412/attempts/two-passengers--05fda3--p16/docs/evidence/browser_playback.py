"""Offline Chromium media-element test. Requires Playwright and system Chromium."""
import base64
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--autoplay-policy=no-user-gesture-required"])
    page=b.new_page()
    print("Chromium",b.version,flush=True)
    for key in "BA":
        data=base64.b64encode((root/f"demo/side-{key}.wav").read_bytes()).decode()
        result=page.evaluate("""async data=>{
          const media=new Audio('data:audio/wav;base64,'+data);
          const ctx=new AudioContext();
          await ctx.resume();
          const src=ctx.createMediaElementSource(media);
          const split=ctx.createChannelSplitter(2);
          src.connect(ctx.destination); src.connect(split);
          const meters=[0,1].map(i=>{const a=ctx.createAnalyser();a.fftSize=2048;split.connect(a,i);return a;});
          const maxima=[0,0]; const buf=new Float32Array(2048); let n=0;
          const poll=setInterval(()=>{for(let i=0;i<2;i++){meters[i].getFloatTimeDomainData(buf);
            for(const x of buf) maxima[i]=Math.max(maxima[i],Math.abs(x));}n++;},20);
          const until=(test,limit)=>new Promise((ok,fail)=>{const begin=performance.now();const task=setInterval(()=>{
            if(test()){clearInterval(task);ok();}else if(performance.now()-begin>limit){clearInterval(task);fail(Error("timeout"));}
          },25);});
          await media.play(); await until(()=>media.currentTime>=2,4500);
          media.pause(); const stop=media.currentTime;
          await new Promise(ok=>setTimeout(ok,300)); const held=media.currentTime;
          await media.play(); await until(()=>media.ended,18000);
          clearInterval(poll); await ctx.close();
          return {duration:media.duration,paused_at:stop,after_300ms:held,ended:media.ended,
             final_time:media.currentTime,sampled_LR_peaks:maxima,meter_polls:n};
        }""",data)
        print(key,json.dumps(result),flush=True)
        assert result["ended"] and result["final_time"]==15 and result["paused_at"]==result["after_300ms"]
        assert min(result["sampled_LR_peaks"])>.05 and max(result["sampled_LR_peaks"])<1
    b.close()

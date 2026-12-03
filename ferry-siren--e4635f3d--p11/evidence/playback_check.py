"""Optional Chromium playback test of the native local WAV page, including analyser readback."""
import base64
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("audio",type=Path)
p.add_argument("--chromium",default="chromium")
p.add_argument("--starts",nargs="+",type=float,default=[0,12,22],help="Chapter starts to meter in seconds")
args=p.parse_args()
with sync_playwright() as engine:
    import shutil
    browser=engine.chromium.launch(executable_path=shutil.which(args.chromium),
        args=["--no-sandbox","--allow-file-access-from-files","--autoplay-policy=no-user-gesture-required"])
    page=browser.new_page()
    pcm = base64.b64encode(args.audio.read_bytes()).decode("ascii")
    page.set_content(f'<audio controls src="data:audio/wav;base64,{pcm}"></audio>')
    outcome=page.evaluate("""async timepoints => {
        const player = document.querySelector('audio,video');
        const ctx = new AudioContext();
        const meter = ctx.createAnalyser();
        const source = ctx.createMediaElementSource(player);
        source.connect(meter).connect(ctx.destination);
        const samples = new Float32Array(meter.fftSize);
        const peaks = timepoints.map(() => 0);
        player.pause(); player.currentTime = 0; player.playbackRate = 2;
        const watch = setInterval(() => {
            meter.getFloatTimeDomainData(samples);
            const idx = timepoints.filter(t => t <= player.currentTime).length-1;
            const rms = Math.sqrt(samples.reduce((a,x)=>a+x*x,0)/samples.length);
            peaks[idx] = Math.max(peaks[idx], rms);
        }, 40);
        const end = new Promise((resolve,reject) => {
            player.addEventListener("ended", resolve, {once:true});
            player.addEventListener("error", reject, {once:true});
            setTimeout(()=>reject(new Error("playback timed out")), 45000);
        });
        await ctx.resume(); await player.play(); await end;
        clearInterval(watch); await ctx.close();
        return {ended:player.ended, duration:player.duration, position:player.currentTime, peak_window_RMS:peaks};
    }""",args.starts)
    assert outcome["ended"] and all(x>.001 for x in outcome["peak_window_RMS"])
    outcome["browser"]=browser.version
    print(json.dumps(outcome,indent=2))
    browser.close()

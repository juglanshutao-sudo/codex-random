"""Regenerate original mono film audio. Requires ffmpeg built with libflite."""
from pathlib import Path
import json, math, struct, subprocess, wave
from tempfile import TemporaryDirectory
ROOT = Path(__file__).resolve().parents[1]
RATE, SPF = 12000,500
films = json.loads(subprocess.check_output(['node','-e','console.log(JSON.stringify(require("./engine.js").films))'],cwd=ROOT))
manifest={}
with TemporaryDirectory() as work:
    for i,f in enumerate(films):
        bounds=[0]
        for n in f['lengths']: bounds.append(bounds[-1]+n)
        pcm=[]
        for k in range(bounds[-1]*SPF):
            t=k/RATE
            f0=[147,98,196][i]
            attack=(0.5+0.5*math.cos(2*math.pi*t/(1.45+.3*i)))**8
            value=(0.035*math.sin(2*math.pi*f0*t)+0.02*math.sin(2*math.pi*(f0*1.5)*t))
            value+=.075*attack*math.sin(2*math.pi*(f0*3)*t)
            pcm.append(round(32767*value))
        regions=[[] for _ in f['lengths']]
        for j,line in enumerate(f['words']):
            wav=Path(work)/'line.wav'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f"flite=text='{line}':voice={'slt' if j==0 else 'kal'}",'-ar',str(RATE),'-ac','1',str(wav)],check=True)
            with wave.open(str(wav),'rb') as voice:
                raw=voice.readframes(voice.getnframes())
                words=[x[0] for x in struct.iter_unpack('<h',raw)]
            active=[k for k,x in enumerate(words) if abs(x)>160]
            words=words[max(0,active[0]-120):active[-1]+121]
            mark=bounds[j+1]*SPF
            begin=mark-round(len(words)*f['split'][j])
            for k,x in enumerate(words):
                pcm[begin+k]=max(-32767,min(32767,round(pcm[begin+k]+1.45*x)))
            for reel in [j,j+1]:
                start=max(bounds[reel],begin//SPF)
                end=min(bounds[reel+1],math.ceil((begin+len(words))/SPF))
                regions[reel].append(dict(start=start-bounds[reel],end=end-bounds[reel],text=line))
        manifest[f['id']]=regions
        with wave.open(str(ROOT/'assets'/(f['id']+'.wav')),'wb') as out:
            out.setparams((1,2,RATE,0,'NONE','not compressed'))
            out.writeframes(b''.join(struct.pack('<h',x) for x in pcm))
(ROOT/'assets/dialogue.js').write_text('globalThis.SpeechMap = '+json.dumps(manifest,indent=2)+';\n')

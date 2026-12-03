from pathlib import Path
import json,csv,subprocess,math
import numpy as np
R=48000
def ensure(*args):subprocess.run(list(map(str,args)),check=True,capture_output=True)
def raw(p):
 b=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-ar','48000','-ac','2','-f','f32le','-'])
 return np.frombuffer(b,'<f4').reshape(-1,2)
s=json.loads(Path('score.json').read_text());s['root_hz']=196
s['chapters'][1].update(lead='wood',pulse=[1]*8,responses=[],marks=[])
T=9.25;d=Path('/tmp/replay-v3/v3fresh');score=d.parent/'p14fresh.json';score.write_text(json.dumps(s))
ensure('python','undertow.py','--score',score,'--period',T,'--out',d)
ensure('python','comparison.py',d)
for folder,T in [(Path('media'),12),(Path('/tmp/replay-v3/v3edited'),7.5),(d,T)]:
 y=raw(folder/'compare.opus');m=raw(folder/'undertow-master.flac');w=round(T*R);g=36000
 assert len(y)==3*w+2*g
 marks=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-of','json',str(folder/'compare.opus')]))['chapters']
 times=[float(x['start_time']) for x in marks];assert times==[0,T+.75,2*(T+.75)]
 clips=[y[i*(w+g):i*(w+g)+w] for i in range(3)]
 reference=m[round(3.5*T*R):round(4.5*T*R)]
 core=slice(2400,-2400)
 corr=[np.corrcoef(reference[core,i],clips[2][core,i])[0,1] for i in range(2)]
 levels=[np.sqrt(np.mean(clip.astype(float)**2)) for clip in clips];delta=20*np.log10(max(levels)/min(levels))
 tail=m[round((9*T+1.05)*R):round((9*T+2.05)*R)].mean(axis=1)
 ix=np.argmax(abs(np.fft.rfft(tail*np.hanning(R),10*R))[1000:2400])+1000
 print(folder,'duration',len(y)/R,'chapters',times,'C/master corr',np.round(corr,6).tolist(),'RMS spread dB',round(delta,5),'coda Hz',ix/10)
 assert min(corr)>.96 and delta<.4 and abs(ix/10-(196 if folder==d else 146.8324))<.2
 if folder==d:
  # Measure attacks in the decoded controls using the earliest rapid growth of broadband energy in short bins.
  for j,side in enumerate(['steady','accelerated']):
   before,after=(T/32,T/32) if j==0 else (T*math.log2(64/63),T*math.log2(33/32))
   timestamps=[]
   for target in [T/2-before,T/2,T/2+after]:
    t=round(target*R)
    section=clips[j][t-240:t+720].mean(axis=1).reshape(-1,48)
    energy=np.sqrt(np.mean(section**2,axis=1))
    attack=int(np.argmax(np.diff(energy)))+1
    timestamps.append((t-240+48*attack)/R)
   intervals=np.diff(timestamps)
   print('decoded',side,'seam intervals',np.round(intervals,6).tolist(),'expected',np.round([before,after],6).tolist())
   assert max(abs(intervals-[before,after]))<.005

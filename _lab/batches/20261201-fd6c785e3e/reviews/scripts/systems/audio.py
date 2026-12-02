"""Independent FFmpeg decode of distributed and freshly rendered masters and two-tone freeze."""
import hashlib,json,subprocess,sys,tempfile,wave
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]).resolve()
def cli(*args):
    cp=subprocess.run([sys.executable,str(p/'spectral_still.py'),*map(str,args)],capture_output=True,text=True)
    assert cp.returncode==0,(args,cp.stderr)
def decode(path):
    cp=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','s16le','-acodec','pcm_s16le','-'],capture_output=True,check=True)
    return np.frombuffer(cp.stdout,'<i2')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); e=p/'examples'
    cli('render',e/'plate.wav',e/'thaw.json',d/'A.wav')
    cli('edit',e/'plate.wav',e/'thaw.json','the-rough-edge',d/'B.json','--duration','2.18')
    cli('render',e/'plate.wav',d/'B.json',d/'B.wav')
    for f,g in [('A','thaw'),('B','thaw-long')]:
        a,b=decode(d/(f+'.wav')),decode(e/(g+'.wav'))
        ledger=json.loads((d/(f+'.ledger.json')).read_text())
        print('P13',f,'frames',len(a),'peak',np.max(abs(a.astype(int))),'rms',round(float(np.sqrt(np.mean(a.astype(float)**2))),2),'PCM equal',np.array_equal(a,b),'published SHA equal',digest(e/(g+'.wav'))==ledger['output_sha256'])
    sr=8000
    t=np.arange(sr)/sr
    src=np.rint(6000*np.cos(2*np.pi*367.2*t)+4000*np.cos(2*np.pi*811.4*t)).astype('<i2')
    with wave.open(str(d/'dual.wav'),'wb') as f:
        f.setparams((1,2,sr,sr,'NONE','')); f.writeframes(src.tobytes())
    score=dict(format='spectral-still/1',title='dual',fft_size=512,start_s=.38,gestures=[dict(id='h',type='hold',duration_s=2)])
    (d/'dual.json').write_text(json.dumps(score))
    cli('render',d/'dual.wav',d/'dual.json',d/'frozen.wav')
    hold=decode(d/'frozen.wav')[2000:14000]
    loop=np.tile(src[3040:3552],24)[:12000]
    def peaks(sig):
        a=np.abs(np.fft.rfft(np.hanning(len(sig))*sig,65536))
        hz=np.fft.rfftfreq(65536,1/sr)
        return [round(float(hz[idx[np.argmax(a[idx])]]),4) for lo,hi in [(320,420),(770,850)] for idx in [np.flatnonzero((lo<hz)&(hz<hi))]]
    print('P13 off-bin dyad input [367.2,811.4] Hz, STFT hold',peaks(hold),'PCM-frame loop',peaks(loop))

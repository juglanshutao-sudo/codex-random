"""Run from the project directory. Verify the delivered media against its score."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from render import Film,SCORE,W,H,FPS,FRAMES

def cli(*args):
    return subprocess.run([sys.executable,'-B','render.py',*args],capture_output=True,text=True)
def ffmpeg(*args):
    return subprocess.check_output(['ffmpeg','-v','error','-i','film/room-seven.mp4',*args])
def main():
    grains=json.loads(Path('evidence/grains.json').read_text())
    checked={}
    film=Film(SCORE['seed'])
    for key,want in grains['rgb_sha256'].items():
        n=int(key)
        source=np.array(film.frame(n))
        assert hashlib.sha256(source.tobytes()).hexdigest()==want
        raw=ffmpeg('-vf',f'select=eq(n\\,{n})','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-')
        decoded=np.frombuffer(raw,'B').reshape(H,W,3)
        error=np.abs(decoded.astype('i2')-source).mean()
        assert error<7
        checked[n]=round(float(error),3)
    assert grains['projected_in_plate_min']==128500
    assert grains['deposited_mass_min_max'][1]-grains['deposited_mass_min_max'][0]<.002
    assert 0<grains['maximum_interframe_travel_px']<W*.04
    print('Source SHA-256 and decoded-frame mean absolute RGB error:',checked)
    print('Per-frame physical constraints:',grains['projected_in_plate_min'],'centres,',grains['maximum_interframe_travel_px'],'px max step')
    sound=ffmpeg('-map','0:a:0','-f','f32le','-acodec','pcm_f32le','-')
    stereo=np.frombuffer(sound,'<f4').reshape(-1,2)
    assert 30*24000<=len(stereo)<=30*24000+1024
    assert np.abs(stereo[:,0]-stereo[:,1]).max()>.05
    def rms(start,end):
        a=stereo[round(start*24000):round(end*24000)]
        return round(float(np.sqrt(np.mean(a*a))),4)
    cue={k:rms(a,b) for k,a,b in [('linen',1.92,2.32),('latch',23.16,23.32),('pause',24.20,24.90),('birds',25.86,26.06)]}
    assert cue['linen']>3*cue['pause'] and cue['latch']>3*cue['pause'] and cue['birds']>cue['pause']
    assert max(SCORE['brushes'])+.61<SCORE['door']
    print('Decoded audio RMS:',cue)
    with TemporaryDirectory() as temp:
        dest=Path(temp)/'frame.png'
        for args in [('frame','--number','540'),('frame','--number','-1'),('frame','--number','0','--seed','-1'),('sheet','--video',str(Path(temp)/'missing.mp4'))]:
            res=cli(*args,'--out',str(dest))
            assert res.returncode==2 and not dest.exists()
            print('Rejected input:',args[:4],res.stderr.strip().splitlines()[-1])
        for seed in (SCORE['seed'],SCORE['seed']+1):
            res=cli('frame','--number','118','--seed',str(seed),'--out',str(dest))
            assert res.returncode==0,res.stderr
            digest=hashlib.sha256(Image.open(dest).tobytes()).hexdigest()
            assert (digest==grains['rgb_sha256']['118'])==(seed==SCORE['seed'])
            print('RGB frame 118 seed',seed,digest)
if __name__=='__main__':
    main()
